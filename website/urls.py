from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path, reverse_lazy

from . import views
from .forms import TenantAuthenticationForm

app_name = "website"
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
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
