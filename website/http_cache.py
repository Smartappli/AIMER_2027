from django.conf import settings
from django.utils.cache import add_never_cache_headers
from django.utils.deprecation import MiddlewareMixin
from django_tenants.utils import get_public_schema_name


class PrivateResponseCacheMiddleware(MiddlewareMixin):
    def process_response(self, request, response):
        if (
            request.tenant.schema_name != get_public_schema_name()
            or settings.SESSION_COOKIE_NAME in request.COOKIES
            or settings.SESSION_COOKIE_NAME in response.cookies
            or "Authorization" in request.headers
        ):
            add_never_cache_headers(response)
        return response
