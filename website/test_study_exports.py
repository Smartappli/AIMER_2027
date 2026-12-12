import copy
import hashlib

from django.template.loader import render_to_string
from django.test import Client as Browser
from django.test import RequestFactory, SimpleTestCase
from django.urls import reverse
from django.utils.translation import override

from imaging.workshop_ml.study_cards import approved_cards

from .study_exports import reviewed_digest
from .tests import HospitalFixtures


class StudyExportRenderingTests(SimpleTestCase):
    def test_only_exact_reviewed_public_cards_get_download_links(self):
        source = approved_cards()["smp", "unet", "1807.10165", "asu-mayo-polyps"]
        displayed = copy.deepcopy(source)
        cell = displayed["fields"]["metrics"]["cells"][0]
        cell.update(extraction_status="confirmed", extractor="docling")
        link = reverse("website:study-export", args=[reviewed_digest(source)])
        match = {"model": "unet", "references": [{"studies": [displayed]}]}
        answer = {
            "catalog_status": "ok",
            "advice": {"candidates": [{"model": "unet", "study": displayed}]},
            "matches": [match],
        }
        rendered = render_to_string("website/evidence_public.html", {"answer": answer})
        self.assertEqual(rendered.count(link), 2)
        self.assertNotIn(
            "/modeles/fiches/",
            render_to_string(
                "website/ballot.html",
                {
                    "alternatives": [("A", [match])],
                    "request": RequestFactory().get("/modeles/evaluations/"),
                },
            ),
        )
        self.assertEqual(cell["extraction_status"], "confirmed")
        cell["value"] = "0.999"
        self.assertNotIn(
            "/modeles/fiches/", render_to_string("website/evidence_public.html", {"answer": answer})
        )
        self.assertEqual(reviewed_digest(source | {"reviewed": False}), "")
        self.assertEqual(reviewed_digest(source | {"private_query": "hospital-only"}), "")


class StudyExportAccessTests(HospitalFixtures):
    def test_members_download_the_hash_addressed_file_in_every_portal_language(self):
        self.alpha.add_user(self.member)
        reader = self.login(self.member, "alpha.localhost")
        official = approved_cards()["ultralytics", "YOLO", "1506.02640", "voc-2007"]
        digest = reviewed_digest(official)
        url = reverse("website:study-export", args=[digest])
        for language in ("fr", "en", "nl", "de"):
            with self.subTest(language=language), override(language):
                result = reader.get(url, HTTP_ACCEPT_LANGUAGE=language)
                self.assertEqual(result.status_code, 200)
                self.assertEqual(hashlib.sha256(result.content).hexdigest(), digest)
                self.assertEqual(result["Content-Type"], "application/json")
                self.assertIn("no-store", result["Cache-Control"])
                self.assertEqual(
                    result["Content-Disposition"],
                    'attachment; filename="ultralytics-YOLO-voc-2007-1506.02640v5.json"',
                )
                self.assertEqual(
                    result.json(), {"schema_version": 1, "language": "en", "card": official}
                )
                self.assertEqual(
                    result.json()["card"]["fields"]["external_validation"],
                    {"status": "not_documented"},
                )
        self.assertEqual(reader.post(url).status_code, 405)
        for invalid in ("unknown", "0" * 64, official["pdf_sha256"]):
            self.assertEqual(
                reader.get(reverse("website:study-export", args=[invalid])).status_code, 404
            )
        owner = self.login(self.alice, "alpha.localhost")
        self.assertEqual(owner.get(url).status_code, 200)
        self.assertEqual(Browser(HTTP_HOST="alpha.localhost").get(url).status_code, 302)
        for host in ("beta.localhost", "gamma.localhost"):
            with self.subTest(host=host):
                reader = self.login(self.member, "alpha.localhost")
                self.assertEqual(reader.get(url).status_code, 200)
                self.assertIn(reader.get(url, HTTP_HOST=host).status_code, (302, 403, 404))
