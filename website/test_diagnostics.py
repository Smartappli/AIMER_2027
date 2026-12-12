import logging
import os
import runpy
import sys
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.mail import EmailMultiAlternatives
from django.test import RequestFactory, SimpleTestCase, override_settings
from django.urls import resolve, reverse
from django.utils.module_loading import import_string

from AIMER2027 import settings as project_settings


def raise_sample_exception(private_local):
    error = ValueError("private-exception-detail")
    error.add_note("private-exception-note")
    raise error


@override_settings(
    ADMINS=["operations@example.test"],
    MAILERS={"default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}},
)
class DiagnosticReportTests(SimpleTestCase):
    def setUp(self):
        env = {"DJANGO_DEBUG": "0", "DJANGO_SECRET_KEY": "x" * 64}
        with patch.dict(os.environ, env):
            config = runpy.run_path(project_settings.__file__)
        self.enterContext(
            override_settings(DEFAULT_EXCEPTION_REPORTER=config["DEFAULT_EXCEPTION_REPORTER"])
        )
        self.handler = import_string(config["LOGGING"]["handlers"]["mail_admins"]["class"])(
            include_html=True
        )
        self.addCleanup(self.handler.close)

    def test_complete_exception_mail_contains_only_diagnostic_locations(self):
        private_id = str(uuid4())
        urlconf = "AIMER2027.urls"
        path = reverse("website:library", args=[private_id], urlconf=urlconf)
        request = RequestFactory().post(
            path + "?q=private-search",
            {
                "title": "private-title",
                "file": SimpleUploadedFile("private-file.txt", b"private-attachment"),
            },
            HTTP_COOKIE="sessionid=private-cookie",
            HTTP_REFERER="https://example.test/private-referrer",
            HTTP_AUTHORIZATION="Bearer private-credential",
        )
        request.resolver_match = resolve(path, urlconf=urlconf)
        request.user = get_user_model()(email="private-user@example.test")
        try:
            raise_sample_exception("private-frame-value")
        except ValueError:
            record = logging.makeLogRecord(
                {
                    "name": "django.request",
                    "levelname": "ERROR",
                    "msg": "Error at %s",
                    "args": (request.get_full_path(),),
                    "request": request,
                    "exc_info": sys.exc_info(),
                    "stack_info": "private-log-stack",
                }
            )
        self.handler.emit(record)
        self.assertIn(private_id, record.getMessage())
        self.assertEqual(record.stack_info, "private-log-stack")
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        assert isinstance(message, EmailMultiAlternatives)
        self.assertEqual(message.to, ["operations@example.test"])
        self.assertIn("ValueError", message.subject)
        ((html, mimetype),) = message.alternatives
        self.assertEqual(mimetype, "text/html")
        assert isinstance(html, str)
        for body in (str(message.body), html):
            self.assertIn("website:library", body)
            self.assertIn("ValueError", body)
            self.assertIn("website.test_diagnostics.raise_sample_exception, line ", body)
        for part in (str(message.subject), str(message.body), html):
            self.assertNotIn(private_id, part)
            self.assertNotIn("private-", part)

    def test_mail_without_traceback_or_named_route(self):
        request = RequestFactory().post(
            "/private-url/", {"text": "private-json"}, content_type="application/json"
        )
        record = logging.makeLogRecord({"msg": "private-log-message", "request": request})
        self.handler.emit(record)
        message = mail.outbox[0]
        self.assertIn("Django error", message.body)
        self.assertNotIn("private-", message.message().as_string())
        with override_settings(ADMINS=[]):
            self.handler.emit(record)
        self.assertEqual(len(mail.outbox), 1)
