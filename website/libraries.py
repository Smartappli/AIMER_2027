"""Tenant-authenticated management and retrieval of private research references."""

import hashlib
import io

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.http import FileResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods

from . import workspace_search as search
from .models import KnowledgeBase, KnowledgeDocument


class BaseForm(forms.Form):
    name = forms.CharField(max_length=100, label=gettext_lazy("Knowledge base name"))
    scope = forms.ChoiceField(choices=KnowledgeBase.Scope.choices, label=gettext_lazy("Visibility"))

    def __init__(self, request, *args, base=None):
        super().__init__(*args)
        if base:
            self.initial.update(name=base.name, scope=base.scope)
            self.fields["scope"].disabled = True
        elif request.user.pk != request.tenant.owner_id:
            self.fields["scope"] = forms.ChoiceField(
                choices=[
                    (scope.value, scope.label)
                    for scope in (KnowledgeBase.Scope.PERSONAL, KnowledgeBase.Scope.GROUP)
                ],
                label=_("Visibility"),
            )
        if base is None or base.scope == KnowledgeBase.Scope.GROUP:
            self.fields["members"] = forms.ModelMultipleChoiceField(
                queryset=request.tenant.user_set.filter(is_active=True)
                .exclude(pk=request.user.pk)
                .order_by("email"),
                required=False,
                label=_("Group readers"),
            )
            if base:
                self.initial["members"] = base.members.values_list("pk", flat=True)

    def clean(self):
        data = super().clean() or {}
        if data.get("scope") != "group" and data.get("members"):
            self.add_error("members", _("Select readers only for a group knowledge base."))
        return data


class DocumentForm(forms.Form):
    title = forms.CharField(max_length=160, label=gettext_lazy("Source title"))
    body = forms.CharField(
        max_length=16000, widget=forms.Textarea, label=gettext_lazy("Research text")
    )

    def clean_body(self):
        value = self.cleaned_data["body"].replace("\r\n", "\n").replace("\r", "\n")
        if "\x00" in value or sum(1 for _ in search.paragraphs(value)) > 64:
            raise forms.ValidationError(_("Use up to 64 passages per source."))
        return value


class QueryForm(forms.Form):
    query = forms.CharField(max_length=160, label=gettext_lazy("Private research question"))


class SourceFilterForm(forms.Form):
    format = forms.ChoiceField(
        required=False,
        label=gettext_lazy("Source format"),
        choices=[
            ("", gettext_lazy("All formats")),
            ("text", gettext_lazy("Text")),
            ("pdf", "PDF"),
        ],
    )


class SourcePositionForm(SourceFilterForm):
    page = forms.IntegerField(required=False, min_value=1)


class PDFForm(forms.Form):
    title = forms.CharField(max_length=160, label=gettext_lazy("Source title"))
    pdf = forms.FileField(
        label=gettext_lazy("PDF with searchable text"),
        widget=forms.ClearableFileInput(attrs={"accept": "application/pdf,.pdf"}),
    )

    def __init__(self, base, data=None, files=None):
        super().__init__(data=data, files=files, auto_id="id_pdf_%s")
        current = base.documents.filter(withdrawn=False, superseded=False, pdf_version__gt=0)
        self.fields["previous"] = forms.UUIDField(
            required=False,
            label=_("Replace a PDF in this base"),
            widget=forms.Select(
                choices=[
                    ("", _("New source")),
                    *(
                        (str(pk), f"{title} · v{version}")
                        for pk, title, version in current.order_by("title", "id").values_list(
                            "pk", "title", "pdf_version"
                        )
                    ),
                ]
            ),
        )

    def clean_pdf(self):
        upload = self.cleaned_data["pdf"]
        if upload.size > search.MAX_PDF_BYTES:
            raise forms.ValidationError(_("The PDF must be 24 MiB or smaller."))
        raw = upload.read(search.MAX_PDF_BYTES + 1)
        try:
            return raw, search.pdf_passages(raw)
        except search.SourceUnavailable as exc:
            raise forms.ValidationError(
                _("The institutional source could not be verified.")
            ) from exc
        except search.InvalidPDF as exc:
            raise forms.ValidationError(
                _("The PDF could not be indexed. Upload a PDF with searchable text.")
            ) from exc


def unavailable(request):
    return render(request, "website/library_unavailable.html", status=503)


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def index(request):
    form = BaseForm(request, request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            data = form.cleaned_data
            base = KnowledgeBase.objects.create(
                tenant=request.tenant, owner=request.user, name=data["name"], scope=data["scope"]
            )
            if base.scope == "group":
                base.members.set(data["members"])
        return redirect("website:library", pk=base.pk)
    return render(
        request,
        "website/libraries.html",
        {"bases": search.visible_bases(request.tenant, request.user), "form": form},
        status=400 if form.is_bound else 200,
    )


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
@sensitive_post_parameters("query", "body")
def detail(request, pk):
    base = get_object_or_404(search.visible_bases(request.tenant, request.user), pk=pk)
    manager = search.can_manage(base, request.user, request.tenant)
    edit = BaseForm(request, base=base) if manager else None
    source = DocumentForm()
    pdf_form = PDFForm(base) if manager else None
    query = QueryForm()
    answer = None
    status = 200
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "search":
            query = QueryForm(request.POST)
            if query.is_valid():
                try:
                    answer = search.retrieve(
                        request.tenant, request.user, pk, query.cleaned_data["query"]
                    )
                except search.SourceUnavailable:
                    return unavailable(request)
            else:
                status = 400
        elif not manager:
            raise PermissionDenied
        elif action == "settings":
            edit = BaseForm(request, request.POST, base=base)
            if edit.is_valid():
                with transaction.atomic():
                    base.name = edit.cleaned_data["name"]
                    base.save(update_fields=["name"])
                    if base.scope == "group":
                        base.members.set(edit.cleaned_data["members"])
                return redirect("website:library", pk=pk)
            status = 400
        elif action == "add":
            source = DocumentForm(request.POST)
            if source.is_valid():
                try:
                    doc = search.store_document(base, **source.cleaned_data)
                    search.sync_document(
                        doc.pk, new_parts=list(search.paragraphs(source.cleaned_data["body"]))
                    )
                except search.SourceUnavailable:
                    return unavailable(request)
                return redirect("website:library", pk=pk)
            status = 400
        elif action == "add-pdf":
            pdf_form = PDFForm(base, request.POST, request.FILES)
            if pdf_form.is_valid():
                data = pdf_form.cleaned_data
                raw, entries = data["pdf"]
                try:
                    doc = search.store_pdf(base, data["title"], raw, entries, data["previous"])
                    if data["previous"] and doc.pk != data["previous"]:
                        search.sync_document(data["previous"])
                    search.sync_document(doc.pk)
                except search.SourceUnavailable:
                    return unavailable(request)
                return redirect("website:library", pk=pk)
            status = 400
        elif action == "delete-base":
            with transaction.atomic():
                locked = KnowledgeBase.objects.select_for_update().get(pk=pk)
                if locked.documents.exists():
                    messages.error(
                        request,
                        _(
                            "Withdraw the sources and finish index cleanup before deleting this base."
                        ),
                    )
                    status = 409
                else:
                    locked.delete()
                    return redirect("website:libraries")
        else:
            return HttpResponseBadRequest()
    inventory = request.GET if request.method == "GET" else {}
    source_filter = SourceFilterForm(inventory)
    documents = None
    pagination_params = {}
    if source_filter.is_valid():
        sources = base.documents.filter(withdrawn=False, superseded=False)
        if source_format := source_filter.cleaned_data["format"]:
            sources = (
                sources.filter(pdf_version=0)
                if source_format == "text"
                else sources.filter(pdf_version__gt=0)
            )
            pagination_params["format"] = source_format
        documents = Paginator(
            sources.only("title", "pdf_version").order_by("title", "id"), 20
        ).get_page(inventory.get("page"))
    else:
        status = 400
    return render(
        request,
        "website/library.html",
        {
            "base": base,
            "manager": manager,
            "edit": edit,
            "source": source,
            "pdf_form": pdf_form,
            "query": query,
            "answer": answer,
            "documents": documents,
            "source_filter": source_filter,
            "pagination_params": pagination_params,
            "inventory_position": pagination_params
            | (
                {"page": documents.number} if documents is not None and documents.number > 1 else {}
            ),
        },
        status=status,
    )


@login_required
@never_cache
@require_GET
def document(request, pk, doc_id):
    doc = get_object_or_404(
        KnowledgeDocument.objects.select_related("base").defer("sealed_pdf"),
        pk=doc_id,
        base_id=pk,
        base__in=search.visible_bases(request.tenant, request.user),
        withdrawn=False,
    )
    try:
        parts = search.read_document(doc)
    except search.SourceUnavailable:
        return unavailable(request)
    pages = (
        dict(doc.passages.filter(page__gt=0).values_list("ordinal", "page"))
        if doc.pdf_version
        else {}
    )
    passages = [(text, pages.get(ordinal)) for ordinal, text in enumerate(parts, 1)]
    versions = None
    if doc.pdf_version and doc.pdf_series:
        versions = (
            doc.base.documents.filter(pdf_series=doc.pdf_series, pdf_version__gt=0, withdrawn=False)
            .order_by("-pdf_version", "pk")
            .values("pk", "pdf_version", "title", "superseded")
        )
    return render(
        request,
        "website/library_document.html",
        {"doc": doc, "passages": passages, "versions": versions},
    )


@login_required
@never_cache
@require_GET
def pdf(request, pk, doc_id, sha256):
    doc = get_object_or_404(
        KnowledgeDocument.objects.select_related("base").defer("sealed"),
        base_id=pk,
        pk=doc_id,
        pdf_sha256=sha256,
        pdf_version__gt=0,
        withdrawn=False,
        base__in=search.visible_bases(request.tenant, request.user),
    )
    try:
        raw = search.unseal(doc, doc.sealed_pdf, "pdf")
    except search.SourceUnavailable:
        return unavailable(request)
    if hashlib.sha256(raw).hexdigest() != sha256:
        return unavailable(request)
    response = FileResponse(
        io.BytesIO(raw), content_type="application/pdf", filename=f"source-v{doc.pdf_version}.pdf"
    )
    response["Content-Security-Policy"] = "sandbox"
    return response


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def remove(request, pk, doc_id):
    base = get_object_or_404(search.visible_bases(request.tenant, request.user), pk=pk)
    if not search.can_manage(base, request.user, request.tenant):
        raise PermissionDenied
    doc = get_object_or_404(
        KnowledgeDocument.objects.defer("sealed", "sealed_pdf"),
        base=base,
        pk=doc_id,
        withdrawn=False,
    )
    position = SourcePositionForm(request.GET)
    params = {k: v for k, v in position.cleaned_data.items() if v} if position.is_valid() else {}
    inventory_url = reverse(
        "website:library", args=[base.pk], query=params, fragment="sources" if params else None
    )
    if request.method == "GET":
        return render(
            request,
            "website/confirm_withdrawal.html",
            {"base": base, "doc": doc, "inventory_url": inventory_url},
        )
    for pk_to_purge in search.withdraw(doc):
        search.sync_document(pk_to_purge)
    return redirect(inventory_url)
