from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.utils.translation import gettext_lazy as tr


class TenantAuthenticationForm(AuthenticationForm):
    username = forms.EmailField(
        label=tr("Adresse e-mail"),
        widget=forms.EmailInput(attrs={"autocomplete": "username", "autofocus": True}),
    )
    password = forms.CharField(
        label=tr("Mot de passe"),
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        tenant = getattr(self.request, "tenant", None)
        if tenant is None or not user.tenants.filter(pk=tenant.pk).exists():
            raise self.get_invalid_login_error()


class MemberForm(forms.Form):
    email = forms.EmailField(
        label=tr("Adresse e-mail"),
        widget=forms.EmailInput(attrs={"placeholder": "nom@exemple.be"}),
    )
