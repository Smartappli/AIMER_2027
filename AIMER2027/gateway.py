"""Internal ASGI entry point for encrypted medical record transfer."""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "AIMER2027.gateway_settings")
application = get_asgi_application()
