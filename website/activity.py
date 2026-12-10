"""Workspace access journal with stable route identifiers and HTTP outcomes."""

import time

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.shortcuts import render
from django.utils.deprecation import MiddlewareMixin
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from django_tenants.utils import get_public_schema_name

from .models import TenantActivity


class TenantActivityMiddleware(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):
        match = request.resolver_match
        tenant = request.tenant
        if (
            tenant.schema_name == get_public_schema_name()
            or match.namespace != "website"
            or not match.url_name
            or match.url_name in {"claim", "update-job", "progress"}
        ):
            return None
        action = match.url_name
        if action == "study-action" and request.method == "POST":
            choice = request.POST.get("action")
            if choice in {"cancel", "decline", "retry-aggregate"}:
                action = f"study-{choice}"
        elif action == "library" and request.method == "POST":
            choice = request.POST.get("action")
            if choice in {"search", "settings", "add", "delete-base"}:
                action = f"library-{choice}"
        request.activity_context = (tenant.pk, request.user.pk, action, time.monotonic())
        return None

    def process_response(self, request, response):
        context = getattr(request, "activity_context", None)
        if context:
            tenant, original_user, action, started = context
            if action == "resume-generation" and response.status_code == 202:
                return response
            actor = original_user or getattr(request, "accepted_user_id", None) or request.user.pk
            if actor is not None:
                TenantActivity.objects.create(
                    tenant_id=tenant,
                    user_id=actor,
                    action=action,
                    method=request.method
                    if request.method
                    in {
                        "GET",
                        "HEAD",
                        "POST",
                        "PUT",
                        "PATCH",
                        "DELETE",
                        "OPTIONS",
                        "TRACE",
                        "CONNECT",
                    }
                    else "OTHER",
                    status=response.status_code,
                    duration_ms=round((time.monotonic() - started) * 1000),
                )
        return response


@login_required
@require_GET
@never_cache
def activity(request):
    if request.user.pk != request.tenant.owner_id:
        raise PermissionDenied
    records = TenantActivity.objects.filter(tenant=request.tenant).order_by("-id")
    page = Paginator(records, 50).get_page(request.GET.get("page"))
    return render(request, "website/activity.html", {"page": page})
