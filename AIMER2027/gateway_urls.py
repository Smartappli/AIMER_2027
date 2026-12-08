from django.urls import path

from website.medical_storage import gateway

urlpatterns = [path("api/v1/medical-objects/", gateway)]
