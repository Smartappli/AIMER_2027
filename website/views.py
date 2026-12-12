from datetime import timedelta
from uuid import uuid4

from asgiref.sync import sync_to_async
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import SetPasswordForm
from django.core.exceptions import PermissionDenied
from django.core.mail import EmailMessage
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as tr
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from django_tenants.utils import get_public_schema_name, schema_context
from tenant_users.tenants.models import ExistsError

from .forms import MemberForm
from .models import Client, ImagingJob, KnowledgeBase
from .teams import dashboard_teams


def render_dashboard(request, member_form=None):
    tenant = request.tenant
    is_owner = tenant.owner_id == request.user.pk
    context = {
        "tenant": tenant,
        "is_owner": is_owner,
        "domain": tenant.get_primary_domain(),
    }
    if tenant.parent_hospital_id is None:
        context["teams"] = dashboard_teams(request)
    if is_owner:
        context["running_jobs"] = tenant.imaging_jobs.filter(
            state=ImagingJob.State.RUNNING, expires__gt=timezone.now()
        ).count()
        context["members"] = tenant.user_set.order_by("email")
        context["invitations"] = tenant.invitations.order_by("email")
        context["member_form"] = member_form if member_form is not None else MemberForm()
        if member_form is not None:
            context["language_next"] = reverse("website:dashboard", fragment="add-title")
    return render(request, "website/dashboard.html", context)


@login_required
@require_GET
async def dashboard(request):
    return await sync_to_async(render_dashboard)(request)


def owned_tenant_for_update(request):
    tenant = Client.objects.select_for_update().get(pk=request.tenant.pk)
    if tenant.owner_id != request.user.pk:
        raise PermissionDenied
    return tenant


def send_invitation(request, tenant, email):
    invitation, _ = tenant.invitations.update_or_create(email=email, defaults={"token": uuid4()})
    link = request.build_absolute_uri(reverse("website:invitation", args=[invitation.token]))
    message = EmailMessage(
        subject=tr("Invitation à un espace AIMER2027"),
        body=tr("Vous êtes invité à rejoindre %(name)s.") % {"name": tenant.name}
        + "\n\n"
        + tr("Accepter l’invitation")
        + f"\n{link}\n",
        to=[email],
    )

    def deliver():
        try:
            message.send()
        except OSError:
            messages.error(
                request,
                tr("L’invitation est enregistrée. L’envoi a échoué, vous pouvez le relancer."),
            )
        else:
            messages.success(
                request, tr("Une invitation a été envoyée à %(email)s.") % {"email": email}
            )

    transaction.on_commit(deliver)


@login_required
@require_POST
@transaction.atomic
def add_member(request):
    tenant = owned_tenant_for_update(request)
    form = MemberForm(request.POST)
    if form.is_valid():
        users = get_user_model().objects
        email = users.normalize_email(form.cleaned_data["email"])
        member = users.filter(email=email).first()
        if member is None:
            send_invitation(request, tenant, email)
            return redirect("website:dashboard")
        elif not member.is_active:
            form.add_error("email", tr("Ce compte ne peut pas être ajouté."))
        else:
            try:
                tenant.add_user(member)
            except ExistsError:
                form.add_error("email", tr("Ce compte est déjà membre de cet espace."))
            else:
                tenant.invitations.filter(email=email).delete()
                messages.success(
                    request, tr("%(email)s a rejoint l’espace.") % {"email": member.email}
                )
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
    member.shared_knowledge_bases.remove(
        *KnowledgeBase.objects.filter(tenant=tenant, scope="group", members=member)
    )
    messages.success(
        request, tr("L’accès de %(email)s à cet espace a été retiré.") % {"email": member.email}
    )
    return redirect("website:dashboard")


@login_required
@require_POST
@transaction.atomic
def cancel_invitation(request, invitation_id):
    tenant = owned_tenant_for_update(request)
    invitation = get_object_or_404(tenant.invitations, pk=invitation_id)
    invitation.delete()
    messages.success(request, tr("L’invitation a été annulée."))
    return redirect("website:dashboard")


def create_invited_account(email, password):
    users = get_user_model().objects
    with schema_context(get_public_schema_name()):
        try:
            return users.create_user(email=email, password=password)
        except ExistsError, IntegrityError:
            # Two tenants may invite the same person. Keep the credentials of
            # the account that completed registration first.
            existing = users.filter(email=email).first()
            if existing is None:
                raise
            return existing


@sensitive_post_parameters("new_password1", "new_password2")
@never_cache
@require_http_methods(["GET", "POST"])
@transaction.atomic
def accept_invitation(request, token):
    tenant = request.tenant
    if request.method == "POST":
        tenant = Client.objects.select_for_update().get(pk=tenant.pk)
    cutoff = timezone.now() - timedelta(seconds=settings.PASSWORD_RESET_TIMEOUT)
    invitation = get_object_or_404(tenant.invitations, token=token, sent_at__gte=cutoff)
    user_model = get_user_model()
    member = user_model.objects.filter(email=invitation.email).first()
    form = None
    if member is None:
        form = SetPasswordForm(
            user_model(email=invitation.email),
            data=request.POST if request.method == "POST" else None,
        )
        if request.method == "POST" and form.is_valid():
            member = create_invited_account(invitation.email, form.cleaned_data["new_password1"])
    if request.method == "POST" and member is not None:
        if not member.is_active:
            raise PermissionDenied
        if not tenant.user_set.filter(pk=member.pk).exists():
            tenant.add_user(member)
        invitation.delete()
        request.accepted_user_id = member.pk
        messages.success(
            request, tr("Invitation acceptée. Vous pouvez vous connecter à cet espace.")
        )
        return redirect("website:login")
    return render(request, "website/invitation.html", {"invitation": invitation, "form": form})
