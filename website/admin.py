from django import forms
from django.conf import settings
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.core.validators import DomainNameValidator, validate_ipv4_address
from django.db.models import Q
from django.forms.models import BaseInlineFormSet
from django.utils.translation import gettext_lazy as tr
from django_tenants.admin import TenantAdminMixin
from django_tenants.utils import get_public_schema_name, remove_www, schema_exists

from .evaluations import PanelForm, invite_hospitals
from .models import Client, Domain, ModelStudy, RecommendationPanel, StudySite


class ClientForm(forms.ModelForm):
    slug = forms.RegexField(
        r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
        max_length=50,
        label=tr("Sous-domaine"),
        help_text=tr("Par exemple, « radiologie » crée radiologie.%(domain)s.")
        % {"domain": settings.TENANT_USERS_DOMAIN},
        error_messages={
            "invalid": tr("Utilisez des minuscules, des chiffres et des tirets entre les mots.")
        },
    )

    class Meta:
        model = Client
        fields = ("name", "institution_type", "slug", "owner", "paid_until", "on_trial")
        labels = {
            "name": tr("Nom"),
            "owner": tr("Propriétaire"),
            "paid_until": tr("Payé jusqu’au"),
            "on_trial": tr("En essai"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        field = self.fields.get("institution_type")
        if isinstance(field, forms.ChoiceField):
            field.choices = Client.InstitutionType.choices
            self.initial["institution_type"] = (
                self.instance.institution_type or Client.InstitutionType.HOSPITAL
            )

    def clean_institution_type(self):
        return (
            self.cleaned_data["institution_type"]
            or self.instance.institution_type
            or Client.InstitutionType.HOSPITAL
        )

    def clean_slug(self):
        slug = self.cleaned_data["slug"]
        schema = slug.replace("-", "_")
        Client._meta.get_field("schema_name").run_validators(schema)
        if (
            slug == "www"
            or schema_exists(schema)
            or Client.objects.filter(schema_name__iexact=schema).exists()
        ):
            raise ValidationError(tr("Cet identifiant est réservé ou déjà utilisé."))
        if Domain.objects.filter(domain__iexact=f"{slug}.{settings.TENANT_USERS_DOMAIN}").exists():
            raise ValidationError(tr("Ce sous-domaine est déjà attribué."))
        return slug


class DomainForm(forms.ModelForm):
    class Meta:
        model = Domain
        fields = ("domain", "is_primary")
        labels = {"domain": tr("Nom de domaine"), "is_primary": tr("Principal")}

    def clean_domain(self):
        host = remove_www(self.cleaned_data["domain"].lower().removesuffix("."))
        if host != "localhost":
            try:
                DomainNameValidator(accept_idna=False)(host)
            except ValidationError:
                try:
                    validate_ipv4_address(host)
                except ValidationError as error:
                    raise ValidationError(
                        tr("Saisissez un nom d’hôte comme acme.localhost, sans port ni chemin.")
                    ) from error
        return host


class DomainFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        primary_count = sum(
            1
            for form in self.forms
            if form.cleaned_data.get("is_primary")
            and not form.cleaned_data.get("DELETE")
            and form.cleaned_data.get("domain")
        )
        if primary_count != 1:
            raise ValidationError(tr("Conservez exactement un domaine principal."))


class DomainInline(admin.TabularInline):
    model = Domain
    form = DomainForm
    formset = DomainFormSet
    extra = 0
    verbose_name = tr("domaine")
    verbose_name_plural = tr("Domaines")


class InstitutionTypeFilter(admin.SimpleListFilter):
    title = tr("Type d’établissement")
    parameter_name = "institution_type"

    def lookups(self, request, model_admin):
        return Client.InstitutionType.choices

    def queryset(self, request, queryset):
        if kind := self.value():
            return queryset.filter(
                Q(institution_type=kind) | Q(parent_hospital__institution_type=kind)
            )
        return queryset


@admin.register(Client)
class ClientAdmin(TenantAdminMixin, admin.ModelAdmin):
    form = ClientForm
    fields = ClientForm.Meta.fields
    list_display = (
        "name",
        "institution_kind",
        "parent_hospital",
        "primary_domain",
        "owner",
        "on_trial",
        "paid_until",
    )
    list_filter = (InstitutionTypeFilter, "on_trial")
    search_fields = ("name", "schema_name", "domains__domain", "owner__email")
    ordering = ("name",)
    inlines = (DomainInline,)

    def get_fields(self, request, obj=None):
        if obj and (obj.parent_hospital_id or obj.schema_name == get_public_schema_name()):
            return tuple(field for field in self.fields if field != "institution_type")
        return self.fields

    @admin.display(description=tr("Type d’établissement"))
    def institution_kind(self, obj):
        return obj.institution_label

    def get_inlines(self, request, obj):
        return self.inlines if obj else ()

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.schema_name == get_public_schema_name():
            return ("slug", "owner")
        return ("slug",) if obj else ()

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("owner", "parent_hospital")
            .prefetch_related("domains")
        )

    @admin.display(description=tr("Domaine principal"))
    def primary_domain(self, obj):
        return next((domain.domain for domain in obj.domains.all() if domain.is_primary), None)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "owner":
            kwargs["queryset"] = db_field.remote_field.model.objects.filter(
                is_active=True
            ).order_by("email")
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def save_model(self, request, obj, form, change):
        # Django wraps the admin change form, including its inlines, in one transaction.
        if not change:
            obj.schema_name = obj.slug.replace("-", "_")
            super().save_model(request, obj, form, change)
            Domain.objects.create(tenant=obj, domain=f"{obj.slug}.{settings.TENANT_USERS_DOMAIN}")
            obj.add_user(obj.owner, is_superuser=True)
            return

        current = Client.objects.select_for_update().get(pk=obj.pk)
        if "owner" in form.changed_data and obj.owner_id != current.owner_id:
            current.transfer_ownership(obj.owner)
        fields = [
            name
            for name in ("name", "institution_type", "paid_until", "on_trial")
            if name in form.changed_data
        ]
        if fields:
            obj.save(update_fields=[*fields, "modified"])

    def has_delete_permission(self, request, obj=None):
        # TenantBase reserves schema deletion for explicit deprovisioning.
        return False


class StudySiteInline(admin.TabularInline):
    model = StudySite
    fields = ("position", "tenant", "declined", "job")
    readonly_fields = fields
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(ModelStudy)
class ModelStudyAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "origin",
        "mode",
        "poisoning_profile",
        "rounds",
        "cancelled",
        "created",
    )
    list_filter = ("mode", "poisoning_profile", "cancelled")
    search_fields = ("title", "seed__hospital__name", "sites__tenant__name")
    readonly_fields = (
        "title",
        "seed",
        "mode",
        "poisoning_profile",
        "rounds",
        "created",
        "cancelled",
    )
    inlines = [StudySiteInline]
    actions = ["cancel_studies"]

    @admin.display(description=tr("Établissement d’origine"), ordering="seed__hospital__name")
    def origin(self, study):
        return study.seed.hospital.name

    @admin.action(description=tr("Annuler les études sélectionnées"), permissions=["change"])
    def cancel_studies(self, request, queryset):
        from .studies import cancel

        for pk in queryset.filter(cancelled=False).values_list("pk", flat=True):
            cancel(pk)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(RecommendationPanel)
class RecommendationPanelAdmin(admin.ModelAdmin):
    form = PanelForm
    list_display = ("question", "goal", "created")
    fields = ("question", "goal", "hospitals")

    def get_fields(self, request, obj=None):
        return ("question", "goal", "created", "edition") if obj else self.fields

    def get_readonly_fields(self, request, obj=None):
        return self.get_fields(request, obj) if obj else ()

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        obj.edition = form.packet["edition"]
        obj.snapshots = form.packet["arms"]
        super().save_model(request, obj, form, change)
        invite_hospitals(obj, form.cleaned_data["hospitals"])
