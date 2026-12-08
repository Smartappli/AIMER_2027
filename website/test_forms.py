from django.core.exceptions import ValidationError
from django.test import RequestFactory, SimpleTestCase

from accounts.models import User

from .admin import ClientForm, DomainForm
from .forms import TenantAuthenticationForm


class DomainFormTests(SimpleTestCase):
    def test_normalizes_routable_hostnames(self):
        for raw, expected in (
            ("WWW.Workshop.LOCALHOST.", "workshop.localhost"),
            ("LOCALHOST.", "localhost"),
            ("127.0.0.1", "127.0.0.1"),
        ):
            with self.subTest(domain=raw):
                form = DomainForm()
                form.cleaned_data = {"domain": raw}
                self.assertEqual(form.clean_domain(), expected)

    def test_rejects_urls_ports_and_invalid_hosts(self):
        for raw in (
            "https://alpha.localhost",
            "alpha.localhost:8000",
            "alpha.localhost/membres",
            "300.0.0.1",
        ):
            with self.subTest(domain=raw):
                form = DomainForm()
                form.cleaned_data = {"domain": raw}
                with self.assertRaises(ValidationError):
                    form.clean_domain()


class ClientFormTests(SimpleTestCase):
    def test_slug_accepts_lowercase_labels_with_internal_hyphens(self):
        field = ClientForm().fields["slug"]
        self.assertEqual(field.clean("workshop-2"), "workshop-2")
        for slug in ("Workshop", "workshop_2", "-workshop", "workshop-", "workshop--2", "a" * 51):
            with self.subTest(slug=slug), self.assertRaises(ValidationError):
                field.clean(slug)

    def test_www_is_reserved(self):
        form = ClientForm()
        form.cleaned_data = {"slug": "www"}
        with self.assertRaisesMessage(ValidationError, "réservé"):
            form.clean_slug()


class TenantAuthenticationFormTests(SimpleTestCase):
    def test_login_requires_a_tenant_on_the_request(self):
        form = TenantAuthenticationForm(request=RequestFactory().get("/connexion/"))
        with self.assertRaises(ValidationError) as error:
            form.confirm_login_allowed(User(email="member@example.test", is_active=True))
        self.assertEqual(error.exception.code, "invalid_login")
