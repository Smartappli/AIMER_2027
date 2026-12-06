from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django_tenants.utils import get_public_schema_name, get_tenant_model

from .models import User


@admin.register(User)
class SharedUserAdmin(UserAdmin):
    fieldsets = ((None, {"fields": ("email", "password", "is_active")}),)
    add_fieldsets = ((None, {"fields": ("email", "usable_password", "password1", "password2")}),)
    list_display = ("email", "is_active")
    list_filter = ("is_active",)
    search_fields = ("email",)
    ordering = ("email",)
    filter_horizontal = ()

    def save_model(self, request, obj, form, change):
        obj.email = User.objects.normalize_email(obj.email)
        super().save_model(request, obj, form, change)
        if not change:
            public = get_tenant_model().objects.get(schema_name=get_public_schema_name())
            public.add_user(obj)

    def has_delete_permission(self, request, obj=None):
        # A profile can belong to several tenants. Use is_active to disable it.
        return False
