from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.http.request import split_domain_port
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as tr
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from django_tenants.utils import get_public_schema_name, schema_context, schema_exists

from .forms import TeamForm
from .models import Client, Domain


def dashboard_teams(request):
    hospital = request.tenant
    listed = hospital.teams.all()
    if hospital.owner_id != request.user.pk:
        listed = listed.filter(user_set=request.user)
    _, port = split_domain_port(request.get_host())
    teams = []
    for team in listed.select_related("owner").prefetch_related("domains").order_by("name", "pk"):
        host = next((d.domain for d in team.domains.all() if d.is_primary), "")
        url = f"{request.scheme}://{host}{':' + port if port else ''}/" if host else ""
        teams.append({"team": team, "url": url, "host": host})
    return teams


def create_team(hospital, form):
    slug = form.cleaned_data["slug"]
    primary = hospital.get_primary_domain()
    if primary is None:
        form.add_error(None, tr("Configurez d’abord le domaine principal de l’établissement."))
        return
    host = f"{slug}.{primary.domain}"
    schema = f"team_{hospital.pk}__{slug.replace('-', '_')}"
    if (
        slug == "www"
        or len(host) > 253
        or hospital.teams.filter(slug=slug).exists()
        or Domain.objects.filter(domain__iexact=host).exists()
        or schema_exists(schema)
    ):
        form.add_error("slug", tr("Ce sous-domaine est indisponible."))
        return
    owner = form.cleaned_data["owner"]
    try:
        with schema_context(get_public_schema_name()), transaction.atomic():
            team = Client.objects.create(
                name=form.cleaned_data["name"],
                slug=slug,
                schema_name=schema,
                owner=owner,
                parent_hospital=hospital,
            )
            Domain.objects.create(tenant=team, domain=host)
            team.add_user(owner, is_superuser=True)
    except IntegrityError:
        # A domain alias may have been registered concurrently in the public admin.
        if not Domain.objects.filter(domain__iexact=host).exists():
            raise
        form.add_error("slug", tr("Ce sous-domaine est indisponible."))


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
@transaction.atomic
def manage(request, pk=None):
    hospitals = Client.objects
    if request.method == "POST":
        hospitals = hospitals.select_for_update()
    hospital = hospitals.get(pk=request.tenant.pk)
    if hospital.parent_hospital_id or hospital.owner_id != request.user.pk:
        raise PermissionDenied
    team = get_object_or_404(hospital.teams, pk=pk) if pk is not None else None
    form = TeamForm(hospital, team, request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        if team is None:
            create_team(hospital, form)
        else:
            with schema_context(get_public_schema_name()):
                team = Client.objects.select_for_update().get(pk=team.pk)
                owner = form.cleaned_data["owner"]
                if team.owner_id != owner.pk:
                    team.transfer_ownership(owner)
                team.name = form.cleaned_data["name"]
                team.save(update_fields=["name", "modified"])
        if not form.errors:
            return redirect("website:dashboard")
    return render(request, "website/team_form.html", {"team": team, "form": form})
