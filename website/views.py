from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST
from tenant_users.tenants.models import ExistsError

from .forms import MemberForm
from .models import Client


def render_dashboard(request, member_form=None):
    tenant = request.tenant
    is_owner = tenant.owner_id == request.user.pk
    context = {
        "tenant": tenant,
        "is_owner": is_owner,
        "domain": tenant.get_primary_domain(),
    }
    if is_owner:
        context["members"] = tenant.user_set.order_by("email")
        context["member_form"] = member_form if member_form is not None else MemberForm()
    return render(request, "website/dashboard.html", context)


@login_required
@require_GET
def dashboard(request):
    return render_dashboard(request)


def owned_tenant_for_update(request):
    tenant = Client.objects.select_for_update().get(pk=request.tenant.pk)
    if tenant.owner_id != request.user.pk:
        raise PermissionDenied
    return tenant


@login_required
@require_POST
@transaction.atomic
def add_member(request):
    tenant = owned_tenant_for_update(request)
    form = MemberForm(request.POST)
    if form.is_valid():
        users = get_user_model().objects
        email = users.normalize_email(form.cleaned_data["email"])
        member = users.filter(email=email, is_active=True).first()
        if member is None:
            form.add_error("email", "Vérifiez l’adresse ou demandez la création du compte à l’administration centrale.")
        else:
            try:
                tenant.add_user(member)
            except ExistsError:
                form.add_error("email", "Ce compte est déjà membre de cet espace.")
            else:
                messages.success(request, f"{member.email} a rejoint l’espace.")
                return redirect("website:dashboard")
    return render_dashboard(request, form)


@login_required
@require_POST
@transaction.atomic
def remove_member(request, user_id):
    tenant = owned_tenant_for_update(request)
    member = get_object_or_404(tenant.user_set, pk=user_id)
    if member.pk == tenant.owner_id:
        raise PermissionDenied
    tenant.remove_user(member)
    messages.success(request, f"L’accès de {member.email} à cet espace a été retiré.")
    return redirect("website:dashboard")
