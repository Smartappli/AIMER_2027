from django.contrib import admin
from django.urls import path
from django.utils.translation import gettext_lazy as _
from django.views.generic import RedirectView
from django.views.i18n import set_language

from website.reviews import review_worker

admin.site.site_header = _("Administration des établissements de santé et de recherche")
admin.site.site_title = _("Administration · AIMER2027")
admin.site.index_title = _("Administration centrale")

urlpatterns = [
    path("api/v1/model-reviews/claim/", review_worker),
    path("api/v1/model-reviews/<uuid:pk>/", review_worker),
    path("language/", set_language, name="set_language"),
    path("", RedirectView.as_view(pattern_name="admin:index"), name="public-home"),
    path("admin/", admin.site.urls),
]
