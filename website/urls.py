from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path, reverse_lazy
from django.views.i18n import set_language

from . import evaluations, imaging_views, learning, studies, teams, views
from .forms import TenantAuthenticationForm

app_name = "website"
urlpatterns = [
    path("language/", set_language, name="set_language"),
    path("atelier/", imaging_views.workshop, name="workshop"),
    path("atelier/demo/", learning.demo, name="demo"),
    path("atelier/validation/", learning.history, name="history"),
    path("atelier/validation/<uuid:pk>/card/", learning.card, name="card"),
    path("atelier/etudes/", studies.index, name="studies"),
    path("atelier/etudes/<uuid:pk>/", studies.detail, name="study"),
    path("atelier/etudes/<uuid:pk>/edit/", studies.index, name="study-edit"),
    path("atelier/etudes/<uuid:pk>/action/", studies.action, name="study-action"),
    path("atelier/etudes/<uuid:pk>/result/", studies.result, name="study-result"),
    path("atelier/progress/", imaging_views.progress, name="progress"),
    path("atelier/result/<uuid:pk>/", imaging_views.result, name="result"),
    path("modeles/evaluations/", evaluations.index, name="evaluations"),
    path("modeles/evaluations/<uuid:pk>/", evaluations.ballot, name="ballot"),
    path("modeles/", imaging_views.evidence, name="evidence"),
    path("api/v1/jobs/claim/", imaging_views.worker, name="claim"),
    path("api/v1/jobs/<uuid:pk>/", imaging_views.worker, name="update-job"),
    path("", views.dashboard, name="dashboard"),
    path("equipes/ajouter/", teams.manage, name="add-team"),
    path("equipes/<int:pk>/", teams.manage, name="edit-team"),
    path(
        "connexion/",
        LoginView.as_view(
            authentication_form=TenantAuthenticationForm,
            template_name="website/login.html",
            next_page=reverse_lazy("website:dashboard"),
        ),
        name="login",
    ),
    path(
        "deconnexion/", LogoutView.as_view(next_page=reverse_lazy("website:login")), name="logout"
    ),
    path("membres/ajouter/", views.add_member, name="add-member"),
    path("membres/<int:user_id>/retirer/", views.remove_member, name="remove-member"),
    path(
        "invitations/<int:invitation_id>/annuler/",
        views.cancel_invitation,
        name="cancel-invitation",
    ),
    path("invitation/<uuid:token>/", views.accept_invitation, name="invitation"),
]
