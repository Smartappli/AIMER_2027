import base64
import json
import re

from django.template.loader import render_to_string
from django.test import SimpleTestCase
from django.utils.translation import override

from .public_citations import citation_download, issued_date


class PublicCitationExportTests(SimpleTestCase):
    def test_rendered_download_contains_only_this_sources_public_records(self):
        paper = {
            "id": "pmid:123",
            "title": "Bêta & segmentation",
            "url": "https://openalex.org/W123",
            "published": "2024-02",
            "doi": "10.1234/example",
            "editorial_status": "retracted",
            "private_note": "restricted note",
        }
        source = {
            "source": "openalex",
            "status": "ok",
            "publications": [paper],
            "attempts": [{"query": "polyp", "strategy": "precise", "status": "ok", "count": 1}],
        }
        other = {
            "source": "pubmed",
            "status": "ok",
            "publications": [
                {
                    "id": "pmid:321",
                    "title": "Another record",
                    "url": "https://pubmed.ncbi.nlm.nih.gov/321/",
                }
            ],
        }
        with override("fr"):
            html = render_to_string(
                "website/evidence_public.html",
                {
                    "answer": {"literature": [source, other]},
                    "submitted": {"q": "restricted question"},
                },
            )
        files = dict(
            re.findall(r'download="([^"]+)" href="data:application/json;base64,([^"]+)"', html)
        )
        self.assertEqual(set(files), {"aimer-openalex.json", "aimer-pubmed.json"})
        self.assertIn("Télécharger ces références (CSL-JSON)", html)
        self.assertEqual(
            json.loads(base64.b64decode(files["aimer-openalex.json"])),
            [
                {
                    "id": "pmid:123",
                    "type": "article-journal",
                    "title": "Bêta & segmentation",
                    "URL": paper["url"],
                    "source": "openalex",
                    "PMID": "123",
                    "DOI": "10.1234/example",
                    "issued": {"date-parts": [[2024, 2]]},
                    "status": "retracted",
                }
            ],
        )
        pubmed = json.loads(base64.b64decode(files["aimer-pubmed.json"]))[0]
        self.assertEqual(pubmed["type"], "document")
        self.assertNotIn("issued", pubmed)
        self.assertNotIn("author", pubmed)

    def test_known_date_precision_and_missing_metadata(self):
        for date, expected in (
            ("2024", [2024]),
            ("2024-02", [2024, 2]),
            ("2024-02-29", [2024, 2, 29]),
        ):
            self.assertEqual(issued_date(date), {"date-parts": [expected]})
        for invalid in ("2023-02-29", "2024-13", "Spring 2025", None):
            self.assertIsNone(issued_date(invalid))
        base = {"source": "arxiv", "status": "ok"}
        entry = {
            "id": "1234.56789",
            "title": "Public record",
            "url": "https://arxiv.org/abs/1234.56789",
        }
        entry["published"] = "2024-12-01"
        encoded = citation_download({**base, "publications": [entry]}).split(",", 1)[1]
        old = json.loads(base64.b64decode(encoded))[0]
        self.assertEqual(old["type"], "article")
        self.assertNotIn("issued", old)
        entry["first_submitted"] = "2020-06-18"
        entry.update(revision="v2", revision_url=entry["url"] + "v2", updated="2024-12-01")
        encoded = citation_download({**base, "publications": [entry]}).split(",", 1)[1]
        item = json.loads(base64.b64decode(encoded))[0]
        self.assertEqual(item["issued"], {"date-parts": [[2020, 6, 18]]})
        self.assertEqual((item["version"], item["URL"]), ("v2", entry["revision_url"]))
        with override("fr"):
            html = render_to_string(
                "website/literature_source.html", {"source": {**base, "publications": [entry]}}
            )
        self.assertIn("Premier dépôt 2020-06-18", html)
        self.assertIn("Dernière révision 2024-12-01", html)
        self.assertIn(f'href="{entry["revision_url"]}"', html)
        incomplete: tuple[dict[str, object], ...] = (
            {"publications": []},
            {"publications": [entry, {"title": "Incomplete"}]},
            {"publications": [entry], "source": "private"},
            {"publications": [entry], "status": "busy"},
        )
        for changes in incomplete:
            self.assertEqual(citation_download({**base, **changes}), "")
