from django.contrib import admin
from django.urls import path
from django.views.generic import RedirectView

admin.site.site_header = "Administration des locataires"
admin.site.site_title = "Administration · AIMER2027"
admin.site.index_title = "Administration centrale"

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="admin:index"), name="public-home"),
    path("admin/", admin.site.urls),
]
