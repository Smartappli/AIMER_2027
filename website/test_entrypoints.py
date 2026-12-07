from io import BytesIO, StringIO
from wsgiref.handlers import SimpleHandler

from asgiref.testing import ApplicationCommunicator
from django.test import AsyncRequestFactory, RequestFactory, TransactionTestCase
from tenant_users.tenants.utils import create_public_tenant

from AIMER2027.asgi import application as asgi_application
from AIMER2027.wsgi import application as wsgi_application

from .models import Client


class PublicEntrypointTests(TransactionTestCase):
    def setUp(self):
        create_public_tenant("localhost", "entrypoint@example.test")
        self.addCleanup(Client.deactivate)

    def test_wsgi_routes_the_public_host_to_the_admin(self):
        request = RequestFactory().get("/", HTTP_HOST="localhost")
        output = BytesIO()
        SimpleHandler(BytesIO(), output, StringIO(), request.environ).run(wsgi_application)
        headers = output.getvalue().split(b"\r\n\r\n", 1)[0].split(b"\r\n")
        self.assertEqual(headers[0].split()[1], b"302")
        self.assertIn(b"Location: /admin/", headers)

    async def test_asgi_routes_the_public_host_to_the_admin(self):
        scope = {**AsyncRequestFactory().get("/").scope, "headers": [(b"host", b"localhost")]}
        client = ApplicationCommunicator(asgi_application, scope)
        await client.send_input({"type": "http.request", "body": b""})
        response = await client.receive_output()
        self.assertEqual(response["type"], "http.response.start")
        self.assertEqual(response["status"], 302)
        headers = {name.lower(): value for name, value in response["headers"]}
        self.assertEqual(headers[b"location"], b"/admin/")
        await client.receive_output()
        await client.wait()
