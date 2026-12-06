import os

from tenant_schemas_celery.app import CeleryApp

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "AIMER2027.settings")

app = CeleryApp("AIMER2027")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
