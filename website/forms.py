from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.utils.translation import gettext_lazy as tr

from .models import ImagingJob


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


class JobArchiveForm(forms.Form):
    task = forms.ChoiceField(
        label=tr("Traitement"),
        required=False,
        choices=[("", tr("All tasks")), *ImagingJob.Task.choices, ("aggregate", tr("Agrégation"))],
    )
    state = forms.ChoiceField(
        label=tr("Job status"),
        required=False,
        choices=[("", tr("All statuses")), *ImagingJob.State.choices],
    )
    job = forms.UUIDField(label=tr("Job identifier (UUID)"), required=False)


class LocalTrainingForm(forms.Form):
    compute_preference = forms.ChoiceField(
        choices=ImagingJob.Compute.choices,
        initial=ImagingJob.Compute.AUTO,
        required=False,
        label=tr("Training device"),
    )
    dataset = forms.SlugField(max_length=80, label=tr("Jeu de données local"))
    epochs = forms.IntegerField(min_value=1, max_value=100, initial=1, label=tr("Époques locales"))


class TeamForm(forms.Form):
    name = forms.CharField(
        max_length=100, label=tr("Nom du service, du laboratoire ou de l’équipe")
    )
    slug = forms.RegexField(
        r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
        max_length=35,
        label=tr("Sous-domaine"),
        error_messages={
            "invalid": tr("Utilisez des minuscules, des chiffres et des tirets entre les mots.")
        },
    )

    def __init__(self, hospital, team, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["owner"] = forms.ModelChoiceField(
            queryset=hospital.user_set.filter(is_active=True).order_by("email"),
            label=tr("Responsable de l’équipe"),
            help_text=tr("Choisissez un membre actif de l’établissement."),
        )
        if team:
            self.fields["slug"].disabled = True
            self.initial.update(name=team.name, slug=team.slug, owner=team.owner_id)
