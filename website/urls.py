from django.contrib.auth.views import LoginView, LogoutView
from django.urls import include, path, reverse_lazy
from django.views.generic import RedirectView
from django.views.i18n import set_language

from . import (
    activity,
    evaluations,
    imaging_views,
    learning,
    libraries,
    studies,
    study_exports,
    teams,
    views,
)
from .forms import TenantAuthenticationForm

app_name = "website"
workshop_urls = [
    path("", imaging_views.workshop, name="workshop"),
    path("jobs/", imaging_views.job_archive, name="job-archive"),
    path("demo/", learning.demo, name="demo"),
    path("annotate/", learning.annotate, name="annotate"),
    path("validation/", learning.history, name="history"),
    path("validation/<uuid:pk>/card/", learning.card, name="card"),
    path(
        "validation/<uuid:pk>/acknowledge/",
        learning.acknowledge_quarantine,
        name="acknowledge-quarantine",
    ),
    path("etudes/", studies.index, name="studies"),
    path("etudes/<uuid:pk>/", studies.detail, name="study"),
    path("etudes/<uuid:pk>/edit/", studies.index, name="study-edit"),
    path("etudes/<uuid:pk>/action/", studies.action, name="study-action"),
    path("etudes/<uuid:pk>/result/", studies.result, name="study-result"),
    path("progress/", imaging_views.progress, name="progress"),
    path("result/<uuid:pk>/", imaging_views.result, name="result"),
]
legacy_workshop_urls = [
    path(
        str(route.pattern),
        RedirectView.as_view(
            pattern_name=f"website:{route.name}",
            permanent=True,
            preserve_request=True,
            query_string=True,
        ),
    )
    for route in workshop_urls
]
urlpatterns = [
    path("modeles/bases/", libraries.index, name="libraries"),
    path("modeles/bases/<uuid:pk>/", libraries.detail, name="library"),
    path(
        "modeles/bases/<uuid:pk>/sources/<uuid:doc_id>/",
        libraries.document,
        name="library-document",
    ),
    path(
        "modeles/bases/<uuid:pk>/sources/<uuid:doc_id>/<str:sha256>.pdf",
        libraries.pdf,
        name="library-pdf",
    ),
    path(
        "modeles/bases/<uuid:pk>/sources/<uuid:doc_id>/withdraw/",
        libraries.remove,
        name="withdraw-source",
    ),
    path("activity/", activity.activity, name="activity"),
    path("language/", set_language, name="set_language"),
    path("workshop/", include(workshop_urls)),
    path("atelier/", include(legacy_workshop_urls)),
    path("modeles/evaluations/", evaluations.index, name="evaluations"),
    path("modeles/evaluations/<uuid:pk>/", evaluations.ballot, name="ballot"),
    path(
        "modeles/evaluations/<uuid:pk>/results.csv",
        evaluations.ballot_results,
        name="ballot-results",
    ),
    path("modeles/", imaging_views.evidence, name="evidence"),
    path("modeles/fiches/<str:digest>.json", study_exports.download, name="study-export"),
    path("modeles/synthese/", imaging_views.resume_generation, name="resume-generation"),
    path("modeles/presenter/", imaging_views.presenter_preference, name="presenter-preference"),
    path("modeles/articles/<str:digest>.pdf", imaging_views.literature_pdf, name="literature-pdf"),
    path("api/v1/jobs/claim/", imaging_views.worker, name="claim"),
    path("api/v1/worker/status/", imaging_views.worker_status, name="worker-status"),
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
