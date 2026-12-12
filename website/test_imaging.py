import hashlib
import io
import json
from datetime import timedelta
from gettext import GNUTranslations
from html import escape
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import httpx
from asgiref.sync import async_to_sync
from botocore.exceptions import ClientError
from django.conf import settings
from django.core import signing
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.template.loader import render_to_string
from django.test import Client as Browser
from django.test import SimpleTestCase, override_settings
from django.utils import timezone
from django.utils.translation import gettext, override

from . import jobs, storage
from .models import ImagingJob, KnowledgeBase, TenantActivity
from .tests import HospitalFixtures

make_object_client = storage.client


class LiteratureRenderingTests(SimpleTestCase):
    def render_source(self, **fields):
        source = {"source": "pubmed", "status": "ok", "publications": [], **fields}
        with override("en"):
            return render_to_string(
                "website/evidence_public.html", {"answer": {"literature": [source]}}
            )

    def test_preview_counts_only_displayed_publications_and_preserves_legacy_results(self):
        paper = {"title": "Polyp study", "url": "https://pubmed.ncbi.nlm.nih.gov/123/"}
        for count in (0, 1, 4):
            with self.subTest(count=count):
                html = self.render_source(limit=4, publications=[paper] * count)
                self.assertIn(f"Publications displayed · {count} · Limit per source · 4", html)
                self.assertEqual(html.count(paper["url"]), count)
                self.assertEqual("no publications to show in this selection" in html, count == 0)
        legacy = self.render_source(publications=[paper])
        self.assertIn(paper["url"], legacy)
        self.assertNotIn("Limit per source", legacy)
        self.assertNotIn("Search strategy", legacy)
        self.assertNotIn("?term=", legacy)

    def test_search_attempts_retain_order_filters_and_report_failures_without_a_count(self):
        initial = {"strategy": "precise", "query": "polyp AND colon", "status": "ok", "count": 0}
        broadened = {"strategy": "broadened", "query": "polyp OR colon", "status": "unavailable"}
        html = self.render_source(
            source="openalex",
            status="unavailable",
            limit=4,
            attempts=[{**initial, "filters": ["type:article"]}, broadened],
        )
        self.assertLess(html.index("Initial search"), html.index("Broadened search"))
        for text in (
            "polyp AND colon",
            "type:article",
            "polyp OR colon",
            "Publications retained · 0",
            "No response was available for this search.",
        ):
            self.assertIn(text, html)
        self.assertNotIn("Publications displayed", html)
        self.assertNotIn("?term=", html)
        busy = self.render_source(status="busy", attempts=[{**broadened, "status": "busy"}])
        self.assertIn("Skipped because the source was busy.", busy)
        self.assertNotIn("Publications retained", busy)
        self.assertNotIn("?term=", busy)
        local = self.render_source(status="local_only")
        self.assertIn("only in the local catalogue", local)
        self.assertNotIn("Search strategy", local)
        self.assertNotIn("Publications displayed", local)


class StudyCellRenderingTests(SimpleTestCase):
    def test_only_untranslated_study_text_uses_the_source_language_across_result_views(self):
        title = 'Fallback title with <em>literal markup</em> & "quotes"'
        finding = "A 40% result with <b>literal text</b>."
        population = "30 training sections from larval Drosophila nervous tissue."
        fields = {
            "population": {"status": "reported", "value": population},
            "metrics": {"status": "reported", "value": finding},
            "annotations": {"status": "reported", "value": ""},
        }
        study = {"reviewed": True, "title": title, "fields": fields}
        answer = {
            "catalog_status": "ok",
            "advice": {"candidates": [{"study": study, "focus": fields["metrics"]}]},
            "metric_comparisons": [{"title": title}],
        }
        for language in ("fr", "nl", "de", "en"):
            with self.subTest(language=language), override(language):
                html = render_to_string("website/evidence_public.html", {"answer": answer})
                for source, count in ((title, 3), (finding, 2)):
                    self.assertEqual(html.count(escape(source)), count)
                    self.assertEqual(
                        html.count(f'<span lang="en">{escape(source)}</span>'),
                        0 if language == "en" else count,
                    )
                translated = escape(gettext(population))
                if language != "en":
                    self.assertNotEqual(translated, population)
                self.assertEqual(html.count(translated), 2)
                self.assertNotIn(f'<span lang="en">{translated}</span>', html)
                self.assertNotIn('<span lang="en"></span>', html)
                self.assertNotIn("<em>literal markup</em>", html)
                self.assertNotIn("<b>literal text</b>", html)

    def test_real_percentage_sentences_use_the_same_keys_in_gettext_and_the_portal(self):
        evidence = json.loads(
            (settings.BASE_DIR / "imaging/evidence/study-cards.json").read_text(encoding="utf-8")
        )
        paper = next(item for item in evidence if item["id"] == "1807.10165")
        metrics = [
            study["fields"]["metrics"][0] for study in paper["studies"] if "ASU" in study["title"]
        ]
        self.assertEqual(len(metrics), 2)
        for language in ("fr", "nl", "de", "en"):
            with (settings.BASE_DIR / "locale" / language / "LC_MESSAGES/django.mo").open(
                "rb"
            ) as stream:
                translations = GNUTranslations(stream)
            for source in metrics:
                expected = translations.gettext(source)
                with self.subTest(language=language, source=source), override(language):
                    if language != "en":
                        self.assertNotEqual(expected, source)
                    self.assertEqual(expected.count("%"), source.count("%"))
                    card = {
                        "reviewed": True,
                        "fields": {"metrics": {"status": "reported", "value": source}},
                    }
                    html = render_to_string("website/study_evidence.html", {"card": card})
                    self.assertIn(expected, html)

    def test_comparison_localizes_scores_and_preserves_published_precision(self):
        comparison = {
            "title": "CVC-ColonDB • published baseline",
            "metric": "mean IoU",
            "publication": "2006.11392v4",
            "table": 2,
            "page": 7,
            "url": "https://arxiv.org/pdf/2006.11392v4#page=7",
            "rows": [
                {"library": "smp", "model": "unet", "variant": "U-Net", "value": "0.444"},
                {"library": "smp", "model": "unetplusplus", "variant": "U-Net++", "value": "0.410"},
            ],
        }
        answer = {"catalog_status": "ok", "metric_comparisons": [comparison]}
        for language, value in (("en", "0.410"), ("fr", "0,410"), ("de", "0,410"), ("nl", "0,410")):
            with self.subTest(language=language), override(language):
                html = render_to_string("website/evidence_public.html", {"answer": answer})
                self.assertIn(value, html)
                self.assertIn(comparison["url"], html)
                self.assertIn('<th scope="row">unetplusplus · smp</th>', html)
                self.assertIn('<th scope="col">mean IoU</th>', html)
        old_response = {"catalog_status": "ok", "matches": []}
        html = render_to_string("website/evidence_public.html", {"answer": old_response})
        self.assertNotIn('id="metric-comparisons-title"', html)

    def test_metric_links_and_check_status_are_rendered_in_each_portal_language(self):
        url = "https://arxiv.org/pdf/1807.10165v1#page=7"
        cell = {
            "name": "IoU (%)",
            "value": "32.12",
            "url": url,
            "page": 7,
            "table": 3,
            "row": 6,
            "column": 4,
            "row_header": [1, "UNet++ w/ DS"],
            "column_header": [2, "colon polyp"],
            "extraction_status": "confirmed",
        }
        card = {
            "reviewed": True,
            "fields": {"metrics": {"status": "reported", "value": "IoU", "cells": [cell]}},
        }
        for language, location, status in (
            ("en", "Page 7, table 3, row 6, column 4", "Cell confirmed by Docling"),
            ("fr", "Page 7, tableau 3, ligne 6, colonne 4", "Cellule confirmée par Docling"),
            ("nl", "Pagina 7, tabel 3, rij 6, kolom 4", "Cel bevestigd door Docling"),
            ("de", "Seite 7, Tabelle 3, Zeile 6, Spalte 4", "Zelle durch Docling bestätigt"),
        ):
            with self.subTest(language=language), override(language):
                html = render_to_string("website/study_evidence.html", {"card": card})
                for phrase in (location, status, url, "32.12", "colon polyp"):
                    self.assertIn(phrase, html)
        cell["extraction_status"] = "needs_review"
        with override("en"):
            self.assertIn(
                "Docling could not confirm this cell",
                render_to_string("website/study_evidence.html", {"card": card}),
            )


@override_settings(WORKER_TOKENS={"alpha": "first", "beta": "second", "gamma": "third"})
class WorkshopTests(HospitalFixtures):
    def test_cold_public_synthesis_resumes_for_the_original_hospital_and_account(self):
        pubmed_url = 'https://pubmed.ncbi.nlm.nih.gov/?term=%22polyp%22%5BTitle%2FAbstract%5D'
        response = httpx.Response(
            200,
            request=httpx.Request("POST", "http://knowledge/recommend"),
            json={
                "route": "rag",
                "generation_status": "warming",
                "catalog_status": "ok",
                "guidance": "Retrieved bibliography",
                "literature": [
                    {
                        "source": "pubmed",
                        "status": "ok",
                        "limit": 4,
                        "publications": [],
                        "attempts": [
                            {
                                "strategy": "precise",
                                "query": '"polyp"[Title/Abstract]',
                                "filters": [],
                                "status": "ok",
                                "count": 0,
                            }
                        ],
                    }
                ],
                "metric_comparisons": [
                    {
                        "title": "Study",
                        "metric": "mean Dice",
                        "publication": "2006.11392v4",
                        "table": 2,
                        "page": 7,
                        "url": "https://arxiv.org/pdf/2006.11392v4#page=7",
                        "rows": [
                            {
                                "library": "smp",
                                "model": "unet",
                                "variant": "U-Net",
                                "value": "0.512",
                            },
                            {
                                "library": "smp",
                                "model": "unetplusplus",
                                "variant": "U-Net++",
                                "value": "0.483",
                            },
                        ],
                    }
                ],
                "matches": [],
            },
        )
        with patch("website.catalogue_client.AsyncClient") as factory:
            client = AsyncMock()
            client.post.return_value = response
            factory.return_value.__aenter__.return_value = client
            body = {"q": "ulcères en coloscopie", "annotations": "masks", "profile": ""}
            first = self.owner.post("/modeles/", body)
            self.assertNotIn("profile", client.post.await_args.kwargs["json"])
            self.assertEqual(client.post.await_args.kwargs["headers"], {"Prefer": "respond-async"})
            self.assertContains(first, "Retrieved bibliography")
            self.assertContains(first, f'href="{pubmed_url}" rel="noreferrer"')
            self.assertContains(first, 'id="metric-comparisons-title"')
            self.assertContains(first, "generation-retry.js")
            ticket = {"ticket": first.context["generation_ticket"]}
            url = "/modeles/synthese/"
            self.alpha.add_user(self.member)
            other_reader = self.login(self.member, "alpha.localhost")
            for browser, payload in (
                (self.second, ticket),
                (other_reader, ticket),
                (self.owner, {"ticket": ticket["ticket"] + "x"}),
            ):
                self.assertEqual(browser.post(url, payload).status_code, 403)
            client.get.assert_not_awaited()

            def state(status):
                return httpx.Response(
                    200,
                    request=httpx.Request("GET", "http://knowledge/generation/status"),
                    json={"status": status},
                )

            client.get.return_value = state("warming")
            pending = self.owner.post(url, ticket)
            self.assertEqual(pending.status_code, 202)
            self.assertEqual(pending["Retry-After"], "3")
            client.post.assert_awaited_once()

            client.get.return_value = state("ready")
            client.post.return_value = httpx.Response(
                200,
                request=response.request,
                json={**response.json(), "generation_status": "no_selection"},
            )
            final = self.owner.post(url, ticket)
            self.assertContains(final, 'data-generation-status="no_selection"')
            self.assertContains(final, f'href="{pubmed_url}" rel="noreferrer"')
            self.assertNotContains(final, body["q"])
            self.assertContains(final, 'id="metric-comparisons-title"')
            self.assertNotContains(final, 'id="generation-retry"')
            self.assertEqual(client.post.await_args_list[0], client.post.await_args_list[1])
            journal = TenantActivity.objects.filter(tenant=self.alpha, action="resume-generation")
            self.assertFalse(journal.filter(status=202).exists())
            self.assertTrue(journal.filter(status=403).exists())
            self.assertTrue(journal.filter(status=200).exists())

    def test_private_and_pre_upgrade_tickets_resume_with_local_literature(self):
        base = KnowledgeBase.objects.create(
            tenant=self.alpha, owner=self.alice, scope="personal", name="Research notes"
        )
        endpoint = httpx.Request("POST", f"{settings.KNOWLEDGE_URL}/recommend")
        with (
            patch("website.catalogue_client.AsyncClient") as factory,
            patch("website.imaging_views.workspace_search.retrieve", return_value={}),
        ):
            client = factory.return_value.__aenter__.return_value
            client.post.return_value = httpx.Response(
                200, json={"generation_status": "warming"}, request=endpoint
            )
            page = self.owner.post(
                "/modeles/",
                {
                    "base": str(base.pk),
                    "private_query": "scanner sites",
                    "literature_scope": "public",
                },
            )
            self.assertContains(page, 'id="generation-retry"')
            local = {"lang": "fr", "literature_scope": "local"}
            self.assertEqual(client.post.await_args.kwargs["json"], local)
            legacy = signing.dumps(
                [str(self.alpha.pk), str(self.alice.pk), {"lang": "fr"}], salt="research-generation"
            )
            client.get.return_value = httpx.Response(
                200, json={"status": "ready"}, request=endpoint
            )
            client.post.return_value = httpx.Response(
                200, json={"generation_status": "no_selection"}, request=endpoint
            )
            for ticket in (page.context["generation_ticket"], legacy):
                resumed = self.owner.post("/modeles/synthese/", {"ticket": ticket})
                self.assertEqual(resumed.status_code, 200)
                self.assertEqual(client.post.await_args.kwargs["json"], local)

    def test_portal_polls_for_pdf_synthesis_after_catalogue_ranking_finishes(self):
        digest = "f" * 64
        quote = "The two sites used different scanners."
        summary_text = "Scanner type varied by site."
        citation = {
            "title": "Segmentation study",
            "page": 7,
            "version": "v2",
            "sha256": digest,
            "quote": quote,
        }
        catalogue = {"route": "rag", "catalog_status": "ok", "generation_status": "no_selection"}
        statement = {"text": summary_text, "citations": [citation]}
        endpoint = httpx.Request("POST", "http://knowledge/recommend")
        with patch("website.catalogue_client.AsyncClient") as factory:
            client = AsyncMock()
            client.get.return_value = httpx.Response(
                200, request=endpoint, json={"status": "ready"}
            )
            client.post.side_effect = [
                httpx.Response(200, request=endpoint, json={**catalogue, "pdf_synthesis": summary})
                for summary in (
                    {"status": "warming", "statements": []},
                    {"status": "generated", "statements": [statement]},
                )
            ]
            factory.return_value.__aenter__.return_value = client
            page = self.owner.post("/modeles/", {"q": "scanner sites"})
            self.assertContains(page, 'id="generation-retry"')
            self.assertContains(page, '<html lang="fr">')
            self.owner.post("/language/", {"language": "en", "next": "/modeles/"})
            self.assertContains(self.owner.get("/modeles/"), '<html lang="en">')
            final = self.owner.post(
                "/modeles/synthese/", {"ticket": page.context["generation_ticket"]}
            )
            self.assertEqual(final["Content-Language"], "fr")
            self.assertContains(final, "Synthèse des PDF cités")
            self.assertEqual(client.post.await_args_list[-1].kwargs["json"]["lang"], "fr")
            self.assertContains(final, summary_text)
            self.assertContains(final, quote)
            self.assertContains(final, f"/modeles/articles/{digest}.pdf?view=1#page=7")
            self.assertNotContains(final, 'id="generation-retry"')

    def test_cold_methods_guide_resumes_without_rankable_models(self):
        question = "What is Dice?"
        pending = {
            "route": "rag",
            "catalog_status": "ok",
            "generation_status": "not_requested",
            "cag_status": "warming",
            "matches": [],
        }
        guide = {
            "route": "cag",
            "generation_status": "applied",
            "guide": {"title": "Methods guide", "passages": [{"text": "Dice measures overlap."}]},
        }
        upstream = httpx.Request("POST", "http://knowledge/recommend")
        with patch("website.catalogue_client.AsyncClient") as factory:
            client = AsyncMock()
            client.get.return_value = httpx.Response(
                200, request=upstream, json={"status": "ready"}
            )
            client.post.side_effect = [
                httpx.Response(200, request=upstream, json=data)
                for data in (pending, pending, guide)
            ]
            factory.return_value.__aenter__.return_value = client
            page = self.owner.post("/modeles/", {"q": question})
            self.assertContains(page, 'id="generation-retry"')
            ticket = {"ticket": page.context["generation_ticket"]}
            self.assertEqual(self.owner.post("/modeles/synthese/", ticket).status_code, 202)
            final = self.owner.post("/modeles/synthese/", ticket)
            self.assertContains(final, question)
            self.assertContains(final, "Dice measures overlap.")
            self.assertNotContains(final, 'id="generation-retry"')

    def setUp(self):
        super().setUp()
        self.owner = self.login(self.alice, "alpha.localhost")
        self.second = self.login(self.bob, "beta.localhost")
        self.store = MagicMock()
        self.store.generate_presigned_url.side_effect = lambda method, Params, ExpiresIn: (
            "http://objects/" + Params["Key"]
        )
        for module in (storage, jobs):
            item = patch.object(module, "client", return_value=self.store)
            item.start()
            self.addCleanup(item.stop)

    def upload(self, task="count", **extra):
        data = {"task": task, "images": SimpleUploadedFile("masked.name.PNG", b"pixels"), **extra}
        return self.owner.post("/workshop/", data)

    def call(self, action=None, job=None, token="first", host="alpha.localhost", **data):
        url = f"/api/v1/jobs/{job['id']}/" if job else "/api/v1/jobs/claim/"
        return Browser(HTTP_HOST=host).post(
            url,
            content_type="application/json",
            data=json.dumps({"action": action, "lease": job["lease"] if job else "", **data}),
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )

    @override_settings(ORTHANC_TENANTS={"alpha"})
    def test_orthanc_descriptor_is_private_and_bound_to_the_authorized_hospital(self):
        uid = "-".join(["a" * 8] * 5)
        values = {"task": "count", "orthanc_id": uid, "orthanc_resource": "series"}
        self.assertContains(self.owner.get("/workshop/?task=count"), 'name="orthanc_id"')
        self.assertNotContains(self.owner.get("/workshop/?task=segment"), 'name="orthanc_id"')
        self.assertNotContains(self.second.get("/workshop/?task=count"), 'name="orthanc_id"')
        self.assertEqual(self.second.post("/workshop/", values).status_code, 400)
        self.assertEqual(
            self.owner.post("/workshop/", {**values, "orthanc_id": "not-an-id"}).status_code, 400
        )
        self.assertEqual(
            self.owner.post("/workshop/", {**values, "task": "segment"}).status_code, 400
        )
        self.assertEqual(self.owner.post("/workshop/", values).status_code, 302)
        job = self.call().json()["job"]
        self.assertEqual((job["tenant_schema"], job["dataset"]), ("alpha", "orthanc"))
        self.assertNotIn(uid, str(job))
        self.assertNotIn(uid, str(ImagingJob.objects.get(pk=job["id"]).inputs))

    def test_three_hospitals_full_count_workflow_and_owner_download(self):
        self.assertContains(self.owner.get("/workshop/"), "Comptage")
        self.assertEqual(self.upload().status_code, 302)
        for host, token in (("beta.localhost", "second"), ("gamma.localhost", "third")):
            with self.subTest(worker=host):
                self.assertEqual(self.call(host=host, token=token).json(), {"job": None})
                self.assertEqual(self.call(token=token).status_code, 403)
        job = self.call().json()["job"]
        self.assertEqual(job["task"], "count")
        self.assertNotIn("masked.name", str(job["inputs"]))
        self.assertEqual(self.call().json(), {"job": None})
        self.assertEqual(self.call("heartbeat", job).status_code, 200)
        for action, args, code in [
            ("done", {}, 409),
            ("progress", {"completed": 2, "total": 1}, 400),
            ("progress", {"completed": 1, "total": 2}, 200),
            ("progress", {"completed": 0, "total": 2}, 400),
            ("progress", {"completed": 2, "total": 3}, 400),
            ("unknown", {}, 400),
            ("progress", {"completed": 2, "total": 2}, 200),
            ("output", {}, 200),
            ("done", {}, 200),
        ]:
            with self.subTest(action=action, args=args):
                self.assertEqual(self.call(action, job, **args).status_code, code)
        progress = self.owner.get("/workshop/progress/").json()["jobs"][0]
        self.assertEqual(
            (progress["state"], progress["completed"], progress["total"]), ("done", 2, 2)
        )
        for browser in (self.second, self.login(self.carol, "gamma.localhost")):
            self.assertEqual(browser.get("/workshop/progress/").json(), {"jobs": []})
            self.assertEqual(browser.get(progress["download"]).status_code, 404)
        self.store.get_object.return_value = {"Body": io.BytesIO(b'{"count":3}')}
        response = self.owner.get(progress["download"])

        async def collect():
            return b"".join([part async for part in response.streaming_content])

        self.assertEqual(async_to_sync(collect)(), b'{"count":3}')
        self.assertTrue(response.headers["Content-Disposition"].endswith('.json"'))

    def test_failed_training_submission_keeps_its_parameters_and_requests_new_files(self):
        parameters = {
            "task": "segment",
            "encoder": "resnet34",
            "decoder": "fpn",
            "compute_preference": "gpu",
            "epochs": "7",
        }
        rejected = self.owner.post(
            "/workshop/?task=count",
            parameters | {"images": SimpleUploadedFile("slice.png", b"image")},
            HTTP_ACCEPT_LANGUAGE="en",
        )
        self.assertContains(rejected, "one matching mask", status_code=400)
        self.assertContains(rejected, "Select the files again", status_code=400)
        self.assertContains(rejected, '<option selected>resnet34</option>', status_code=400)
        self.assertContains(rejected, '<option selected>fpn</option>', status_code=400)
        self.assertContains(rejected, 'value="gpu" selected', status_code=400)
        self.assertContains(rejected, 'value="7"', status_code=400)
        self.assertNotContains(rejected, "slice.png", status_code=400)
        self.assertFalse(ImagingJob.objects.exists())
        response = self.owner.post(
            "/workshop/",
            parameters
            | {
                "images": SimpleUploadedFile("slice.png", b"image"),
                "masks": SimpleUploadedFile("slice.png", b"mask"),
            },
        )
        self.assertEqual(response.status_code, 302)
        job = ImagingJob.objects.get()
        self.assertEqual((job.encoder, job.decoder, job.epochs), ("resnet34", "fpn", 7))
        self.assertEqual(job.compute_preference, "gpu")

    def test_owner_switches_the_language_of_the_workshop(self):
        labels = {
            "fr": ("Workshop d’imagerie", "Comptage d’instances"),
            "en": ("Imaging workshop", "Instance counting"),
            "nl": ("Workshop beeldvorming", "Instanties tellen"),
            "de": ("Workshop für Bildgebung", "Instanzzählung"),
        }
        for language, (heading, label) in labels.items():
            response = self.owner.post("/language/", {"language": language, "next": "/workshop/"})
            self.assertRedirects(response, "/workshop/", fetch_redirect_response=False)
            page = self.owner.get("/workshop/")
            self.assertContains(page, f'lang="{language}"')
            self.assertContains(page, f"<h1>{heading}</h1>", html=True)
            self.assertContains(page, label)
            form = self.owner.get("/workshop/?task=federated")
            with override(language):
                advice = gettext(
                    "Federated training uses the resnet18 encoder and unet decoder. "
                    "The study images and masks stay on the institution’s worker."
                )
            self.assertContains(form, advice)
            self.assertNotContains(form, 'type="file"')
            self.assertNotContains(form, 'name="encoder"')

    def test_worker_resource_samples_follow_the_lease_and_owner_scope(self):
        self.upload()
        job = self.call().json()["job"]
        metrics = {
            "wall_seconds": 4.5,
            "cpu_seconds": 5,
            "cpu_percent": 111.1,
            "rss_mib": 25,
            "peak_rss_mib": 30,
            "disk_total_gib": 100,
            "disk_free_gib": 65,
            "disk_used_gib": 35,
            "io_read_mib": 12,
            "io_write_mib": 0.5,
            "network_received_bytes": 17,
            "network_sent_bytes": 9,
        }
        for invalid in (
            None,
            {},
            {**metrics, "user": "private"},
            {**metrics, "rss_mib": 99},
            {**metrics, "cpu_seconds": True},
            {**metrics, "cpu_percent": -2},
        ):
            self.assertEqual(self.call("heartbeat", job, resources=invalid).status_code, 400)
        self.assertEqual(
            self.call("progress", job, completed=1, total=3, resources=metrics).status_code, 200
        )
        older = {**metrics, "wall_seconds": 1, "network_sent_bytes": 0}
        self.assertEqual(self.call("heartbeat", job, resources=older).status_code, 200)
        progress = self.owner.get("/workshop/progress/").json()["jobs"][0]
        self.assertEqual(progress["resources"], metrics)
        self.assertIn("111.1%", progress["resource_label"])
        self.assertIn("17", progress["resource_label"])
        self.assertNotIn(job["id"], self.second.get("/workshop/progress/").content.decode())
        next_sample = {**metrics, "peak_rss_mib": 28, "wall_seconds": 5}
        self.assertEqual(self.call("heartbeat", job, resources=next_sample).status_code, 200)
        self.assertEqual(ImagingJob.objects.get().resources["peak_rss_mib"], 30)
        ImagingJob.objects.filter(pk=job["id"]).update(
            expires=timezone.now() - timedelta(seconds=1)
        )
        retry = self.call().json()["job"]
        self.assertNotEqual(job["lease"], retry["lease"])
        self.assertEqual(self.call("heartbeat", job, resources=metrics).status_code, 409)
        self.assertEqual(ImagingJob.objects.get().resources, {})
        self.assertEqual(self.call("heartbeat", retry).status_code, 200)
        timing = {"wall_seconds": 1, "cpu_seconds": 0.6, "cpu_percent": 60}
        self.assertEqual(
            self.call(
                "heartbeat", retry, resources={**timing, "network_sent_bytes": 0.5}
            ).status_code,
            400,
        )
        self.assertEqual(self.call("heartbeat", retry, resources=timing).status_code, 200)
        result = self.owner.get("/workshop/progress/").json()["jobs"][0]
        self.assertEqual(result["resources"], timing)
        self.assertIn("60%", result["resource_label"])

    def test_old_workshop_links_and_form_submissions_reach_the_canonical_routes(self):
        card = f"validation/{uuid4()}/card/?tag=a%2Bb&tag=c"
        self.assertRedirects(
            self.owner.get(f"/atelier/{card}"),
            f"/workshop/{card}",
            status_code=308,
            fetch_redirect_response=False,
        )
        response = self.owner.post("/atelier/", {"task": "federated"}, follow=True)
        self.assertEqual(response.redirect_chain, [("/workshop/", 308), ("/workshop/", 302)])
        self.assertEqual(ImagingJob.objects.get().task, "federated")

    def test_expiry_retry_cannot_overwrite_another_attempt_or_site(self):
        self.upload()
        first = self.call().json()["job"]
        ImagingJob.objects.filter(pk=first["id"]).update(
            expires=timezone.now() - timedelta(seconds=1)
        )
        second = self.call().json()["job"]
        self.assertNotEqual(first["lease"], second["lease"])
        self.assertEqual(self.call("failed", first).status_code, 409)
        self.assertEqual(
            self.call("failed", second, token="second", host="beta.localhost").status_code, 409
        )
        self.assertEqual(self.call("failed", second).status_code, 200)
        self.assertEqual(self.owner.get("/workshop/progress/").json()["jobs"][0]["attempt"], 2)

    def test_upload_validation_and_local_federation(self):
        self.assertEqual(self.upload("segment").status_code, 400)
        for extra in (
            {"epochs": "300"},
            {"encoder": "unknown"},
            {"images": SimpleUploadedFile("a.txt", b"x")},
            {"task": "invalid"},
            {"images": SimpleUploadedFile("a.png", b"")},
            {"images": [SimpleUploadedFile("a.png", b"x"), SimpleUploadedFile("a.tif", b"x")]},
        ):
            self.assertEqual(self.upload(**extra).status_code, 400)
        self.assertEqual(self.upload("federated").status_code, 400)
        self.assertEqual(self.owner.post("/workshop/", {"task": "federated"}).status_code, 302)
        job = self.call().json()["job"]
        self.assertEqual((job["inputs"], job["study"]), ([], settings.FEDERATION_STUDY))
        self.assertEqual(
            self.upload(
                "segment", masks=SimpleUploadedFile("masked.name.tif", b"mask")
            ).status_code,
            302,
        )
        self.assertIsNone(self.call().json()["job"])
        self.assertEqual(self.call("failed", job).status_code, 200)
        self.assertEqual(set(self.call().json()["job"]["inputs"][0]), {"image", "mask"})
        self.store.upload_fileobj.side_effect = ClientError(
            {"Error": {"Code": "503", "Message": "offline"}}, "PutObject"
        )
        self.assertContains(self.upload(), "Stockage", status_code=400)
        self.assertTrue(ImagingJob.objects.filter(state="failed").exists())
        self.store.delete_objects.assert_called_once()

    def test_membership_worker_input_and_scientific_service(self):
        self.alpha.add_user(self.member)
        member = self.login(self.member, "alpha.localhost")
        self.assertEqual(member.get("/workshop/").status_code, 403)
        self.assertEqual(member.get("/workshop/progress/").status_code, 403)
        self.assertEqual(Browser(HTTP_HOST="alpha.localhost").get("/workshop/").status_code, 302)
        self.upload()
        job = self.call().json()["job"]
        for raw in ("{", "[]"):
            response = Browser(HTTP_HOST="alpha.localhost").post(
                f"/api/v1/jobs/{job['id']}/",
                data=raw,
                content_type="application/json",
                HTTP_AUTHORIZATION="Bearer first",
            )
            self.assertEqual(response.status_code, 400)
        self.assertContains(member.get("/modeles/"), "Catalogue")
        with patch("website.catalogue_client.AsyncClient") as client:
            response = MagicMock()
            response.json.return_value = {
                "guidance": "Test evidence",
                "catalog_status": "ok",
                "vector_status": "unavailable",
                "generation_status": "unavailable",
                "matches": [
                    {
                        "model": "unet",
                        "references": [
                            {
                                "title": "Public study",
                                "url": "https://arxiv.org/abs/1505.04597",
                                "also_found_by": "arXiv",
                            }
                        ],
                    }
                ],
            }
            get = AsyncMock(return_value=response)
            client.return_value.__aenter__.return_value.post = get
            page = member.get("/modeles/?goal=count&public_query=microscopy")
            self.assertContains(page, "Test evidence")
            self.assertContains(page, "recherche vectorielle est indisponible")
            self.assertContains(page, "générateur privé est indisponible")
            self.assertContains(page, "Également trouvé par arXiv")
            self.assertFalse(client.call_args.kwargs["trust_env"])
            call = get.await_args
            assert call is not None
            self.assertEqual(call.kwargs["json"]["public_query"], "microscopy")
            passage = {
                "url": "https://arxiv.org/pdf/2006.11392v4#page=7",
                "page": 7,
                "quote": "0.512",
            }
            metric = {"status": "reported", "value": "Mean Dice 0.512", "passages": [passage]}
            study = {
                "title": "CVC-ColonDB",
                "publication_id": "2006.11392",
                "version": "v4",
                "reviewed": True,
                "fields": {
                    "metrics": metric,
                    "population": {"status": "not_documented"},
                    "external_validation": {"status": "not_documented"},
                },
            }
            response.json.return_value["advice"] = {
                "status": "candidates",
                "focus_field": "metrics",
                "follow_up": "Which patient-level split will you use?",
                "candidates": [
                    {
                        "model": "unet",
                        "library": "smp",
                        "study": study,
                        "focus": metric,
                    }
                ],
            }
            inputs = {
                "q": "Compare polyp segmentation",
                "goal": "segmentation",
                "annotations": "masks",
                "audience": "analyst",
            }
            for lang, heading in (
                ("en", "Models to compare"),
                ("fr", "Modèles à comparer"),
                ("nl", "Te vergelijken modellen"),
                ("de", "Zu vergleichende Modelle"),
            ):
                page = member.post("/modeles/", inputs, HTTP_ACCEPT_LANGUAGE=lang)
                self.assertContains(page, heading)
                self.assertContains(page, "https://arxiv.org/pdf/2006.11392v4#page=7")
                self.assertContains(page, "Which patient-level split")
                call = get.await_args
                assert call is not None
                self.assertEqual(call.kwargs["json"], {**inputs, "lang": lang})
            response.json.return_value = {
                "route": "cag",
                "guide": {
                    "title": "Public methods guide",
                    "url": "https://doi.org/10.1186/s12880-015-0068-x",
                    "passages": [{"text": "Dice measures overlap."}],
                },
            }
            page = member.post("/modeles/", {"q": "What is Dice?"}, HTTP_ACCEPT_LANGUAGE="en")
            self.assertContains(
                page, '<h2 id="public-evidence-heading" tabindex="-1">What is Dice?</h2>', html=True
            )
            self.assertContains(page, "Dice measures overlap.")
            self.assertContains(page, "https://doi.org/10.1186/s12880-015-0068-x")
            self.assertNotContains(page, "Models to compare")
            get.side_effect = httpx.ConnectError("unavailable")
            self.assertContains(member.get("/modeles/?goal=count"), "indisponible", status_code=503)

    def test_scientific_catalogue_reports_upstream_errors(self):
        req = httpx.Request("POST", "http://knowledge/recommend")
        for reply, status in (
            (httpx.Response(400, request=req), 502),
            (httpx.Response(503, request=req), 503),
            (httpx.Response(200, content=b"invalid JSON", request=req), 502),
            (httpx.Response(200, json=[], request=req), 502),
            (httpx.Response(200, json={"pdf_synthesis": None}, request=req), 502),
            (httpx.Response(200, json={"cag_status": []}, request=req), 502),
            (httpx.Response(200, json={"pdf_synthesis": {"status": []}}, request=req), 502),
        ):
            with self.subTest(reply=reply), patch("website.catalogue_client.AsyncClient") as api:
                api.return_value.__aenter__.return_value.post = AsyncMock(return_value=reply)
                self.assertContains(
                    self.owner.get("/modeles/?goal=count"), "indisponible", status_code=status
                )

    def test_catalogue_http_contract_during_continuation(self):
        requests = []
        state = {"status": "ready"}
        recommendation: dict = {"pdf_synthesis": {"status": "warming"}}

        def respond(request):
            requests.append((request.method, request.url.path))
            if request.url.path == "/generation/status":
                self.assertEqual(request.extensions["timeout"]["read"], 3)
                return httpx.Response(200, json=state)
            self.assertEqual(request.extensions["timeout"]["read"], 45)
            self.assertEqual(request.headers["Prefer"], "respond-async")
            self.assertEqual(json.loads(request.content), {"goal": "count", "lang": "fr"})
            return httpx.Response(200, json=recommendation)

        real = httpx.AsyncClient
        with patch(
            "website.catalogue_client.AsyncClient",
            side_effect=lambda **kw: real(transport=httpx.MockTransport(respond), **kw),
        ):
            first = self.owner.get("/modeles/?goal=count")
            self.assertContains(first, 'id="generation-retry"')
            ticket = {"ticket": first.context["generation_ticket"]}
            url = "/modeles/synthese/"
            state["status"] = "warming"
            waiting = self.owner.post(url, ticket)
            self.assertEqual(waiting.status_code, 202)
            self.assertEqual(waiting["Retry-After"], "3")
            self.assertEqual(requests, [("POST", "/recommend"), ("GET", "/generation/status")])
            state["status"] = "unavailable"
            self.assertEqual(self.owner.post(url, ticket).status_code, 503)
            state["status"] = "ready"
            for recommendation in (
                {},
                {"generation_status": None},
                {"generation_status": "applied", "pdf_synthesis": []},
            ):
                with self.subTest(recommendation=recommendation):
                    self.assertEqual(self.owner.post(url, ticket).status_code, 503)
                    self.assertEqual(
                        requests[-2:], [("GET", "/generation/status"), ("POST", "/recommend")]
                    )
            recommendation = {"generation_status": "applied"}
            self.assertContains(self.owner.post(url, ticket), 'data-generation-status="applied"')

    def test_catalogue_accepts_a_multipart_form_with_no_profile_selected(self):
        body = (
            '--form\r\nContent-Disposition: form-data; name="q"\r\n\r\nWhat is Dice?\r\n'
            '--form\r\nContent-Disposition: form-data; name="profile"; filename=""\r\n'
            'Content-Type: application/octet-stream\r\n\r\n\r\n--form--\r\n'
        ).encode()
        with patch("website.catalogue_client.AsyncClient") as api:
            post = AsyncMock(
                return_value=httpx.Response(
                    200,
                    json={"catalog_status": "ok"},
                    request=httpx.Request("POST", "http://knowledge/recommend"),
                )
            )
            api.return_value.__aenter__.return_value.post = post
            reply = self.owner.post(
                "/modeles/",
                body,
                content_type="multipart/form-data; boundary=form",
                HTTP_ACCEPT_LANGUAGE="en",
            )
        self.assertEqual(reply.status_code, 200)
        post.assert_awaited_once_with(
            f"{settings.KNOWLEDGE_URL}/recommend",
            json={"q": "What is Dice?", "lang": "en"},
            headers={"Prefer": "respond-async"},
        )

    def test_input_profile_stays_local_and_archived_pdf_requires_membership(self):
        member = self.login(self.alice, self.alpha_domain.domain)
        report = {
            "version": 1,
            "images": 3,
            "formats": {"2d": 3, "slide": 0, "volume": 0},
            "dimensions": {"width": [300, 400], "height": [250, 250], "planes": [1, 1]},
            "annotations": {"masks": 2, "image_labels": 0, "instances": 0},
            "misaligned_masks": 0,
        }
        pdf = b"%PDF-example"
        digest = hashlib.sha256(pdf).hexdigest()
        article = {
            "id": "pmid:1",
            "title": "Study PDF",
            "sha256": digest,
            "license": "cc-by",
            "url": "https://pubmed.ncbi.nlm.nih.gov/1/",
            "pdf_url": "https://arxiv.org/pdf/1807.10165v1#page=2",
            "page": 2,
            "version": "v1",
            "passage": "A cited passage.",
            "extractor": "docling-ocr",
        }
        sent = []

        def responder(req):
            if req.method == "POST":
                sent.append(json.loads(req.content))
                return httpx.Response(
                    200,
                    json={
                        "catalog_status": "ok",
                        "article_passages": [article],
                        "pdf_synthesis": {
                            "status": "generated",
                            "statements": [
                                {
                                    "text": "The study compared the protocols.",
                                    "citations": [{**article, "quote": "A cited passage."}],
                                }
                            ],
                        },
                    },
                )
            return httpx.Response(200, content=pdf)

        real = httpx.AsyncClient

        def client(**kwargs):
            return real(transport=httpx.MockTransport(responder), **kwargs)

        with (
            patch("website.catalogue_client.AsyncClient", side_effect=client),
            patch("website.imaging_views.httpx.AsyncClient", side_effect=client),
        ):
            path = f"/modeles/articles/{digest}.pdf"
            upload = SimpleUploadedFile("summary.json", json.dumps(report).encode())
            result = member.post(
                "/modeles/", {"goal": "segmentation", "profile": upload}, HTTP_ACCEPT_LANGUAGE="en"
            )
            self.assertContains(result, "Width × height")
            self.assertContains(result, "Profiled images · 3")
            self.assertContains(
                result, "Annotation coverage for the selected task · Pixel masks · 2 / 3"
            )
            self.assertContains(result, "Identify the labelled subset")
            self.assertContains(result, "This profile does not compare patient pseudonyms")
            self.assertContains(result, path + "#page=2")
            self.assertContains(result, path + "?view=1#page=2")
            self.assertContains(result, "p. 2 · version v1")
            self.assertContains(result, "The study compared the protocols.")
            self.assertContains(result, "Text recovered by OCR")
            self.assertEqual(
                sent,
                [
                    {
                        "goal": "segmentation",
                        "lang": "en",
                        "format": "2d",
                        "annotations": "masks",
                        "data_status": "partial",
                    }
                ],
            )
            self.assertEqual(member.get(path).content, b"%PDF-example")
            inline = member.get(path + "?view=1")
            self.assertEqual(inline.content, pdf)
            self.assertEqual(inline["Content-Security-Policy"], "sandbox")
            self.assertEqual(inline["Content-Disposition"], f'inline; filename="{digest}.pdf"')
            self.assertEqual(member.get("/modeles/articles/invalid.pdf").status_code, 404)
            self.assertEqual(Browser(HTTP_HOST=self.alpha_domain.domain).get(path).status_code, 302)
            report.update(formats={"2d": 2, "volume": 1, "slide": 0}, misaligned_masks=1)
            result = member.post(
                "/modeles/",
                {
                    "goal": "segmentation",
                    "profile": SimpleUploadedFile("mixed.json", json.dumps(report).encode()),
                },
                HTTP_ACCEPT_LANGUAGE="en",
            )
            for notice in (
                "Split the dataset by image format",
                "Check image and mask alignment",
                "Identify the labelled subset",
            ):
                self.assertContains(result, notice)
            self.assertEqual(
                sent[-1],
                {
                    "goal": "segmentation",
                    "lang": "en",
                    "annotations": "masks",
                    "data_status": "mixed_format",
                },
            )
            for raw in (b"{}", b"x" * 4097):
                result = member.post(
                    "/modeles/", {"profile": SimpleUploadedFile("invalid.json", raw)}
                )
                self.assertEqual(result.status_code, 400)
            self.assertEqual(len(sent), 2)

    def test_profile_inspection_does_not_start_a_public_or_private_search(self):
        member = self.login(self.alice, self.alpha_domain.domain)
        base = KnowledgeBase.objects.create(
            tenant=self.alpha, owner=self.alice, scope="personal", name="My research"
        )
        report = {
            "version": 1,
            "images": 1,
            "formats": {"2d": 1, "slide": 0, "volume": 0},
            "dimensions": {"width": [8, 8], "height": [8, 8], "planes": [1, 1]},
            "annotations": {"masks": 1, "image_labels": 0, "instances": 0},
            "misaligned_masks": 0,
        }
        fields = {
            "base": str(base.pk),
            "private_query": "unsubmitted private question",
            "public_query": "unsubmitted public topic",
            "intent": "inspect",
        }
        with (
            patch("website.catalogue_client.AsyncClient") as http,
            patch("website.imaging_views.workspace_search.retrieve") as retrieve,
        ):
            response = member.post(
                "/modeles/",
                {
                    **fields,
                    "profile": SimpleUploadedFile("local.json", json.dumps(report).encode()),
                },
                HTTP_ACCEPT_LANGUAGE="en",
            )
            self.assertContains(response, "Profile checked on this portal.")
            self.assertContains(
                response, "A private knowledge base also requires a private question."
            )
            self.assertEqual(response.context["input_profile"], report)
            self.assertEqual(response.context["submitted"]["base"], str(base.pk))
            self.assertNotContains(response, "unsubmitted")
            self.assertFalse(response.context["generation_ticket"])
            missing = member.post("/modeles/", fields, HTTP_ACCEPT_LANGUAGE="en")
            self.assertContains(
                missing, "Choose an aggregate JSON profile to check.", status_code=400
            )
            self.assertEqual(member.get("/modeles/", {"intent": "inspect"}).status_code, 400)
            self.assertEqual(
                member.post("/modeles/", {**fields, "intent": "other"}).status_code, 400
            )
            http.assert_not_called()
            retrieve.assert_not_called()

        recommendation = httpx.Response(
            200, json={}, request=httpx.Request("POST", f"{settings.KNOWLEDGE_URL}/recommend")
        )
        with (
            patch("website.catalogue_client.AsyncClient.post", return_value=recommendation) as call,
            patch("website.imaging_views.workspace_search.retrieve", return_value={}) as retrieve,
        ):
            search = member.post(
                "/modeles/",
                {
                    "base": str(base.pk),
                    "private_query": "re-entered question",
                    "profile": SimpleUploadedFile("local.json", json.dumps(report).encode()),
                },
                HTTP_ACCEPT_LANGUAGE="en",
            )
            self.assertEqual(search.status_code, 200)
            self.assertFalse(search.context["profile_inspected"])
            call.assert_awaited_once_with(
                f"{settings.KNOWLEDGE_URL}/recommend",
                json={
                    "lang": "en",
                    "annotations": "masks",
                    "format": "2d",
                    "data_status": "ready",
                    "literature_scope": "local",
                },
                headers={"Prefer": "respond-async"},
            )
            retrieve.assert_called_once_with(self.alpha, self.alice, base.pk, "re-entered question")

    def test_profile_errors_identify_the_file_and_keep_only_validated_selections(self):
        member = self.login(self.alice, self.alpha_domain.domain)
        base = KnowledgeBase.objects.create(
            tenant=self.alpha, owner=self.alice, scope="personal", name="My research"
        )
        criteria = {
            "goal": "classification",
            "format": "slide",
            "annotations": "image_labels",
            "audience": "analyst",
            "model": "DraftModel",
            "q": "draft question",
            "public_query": "draft keywords",
        }
        with (
            patch("website.catalogue_client.AsyncClient") as http,
            patch("website.imaging_views.workspace_search.retrieve") as retrieve,
        ):
            private_fields = {"base": str(base.pk), "private_query": "unsubmitted private draft"}
            reminder = "Enter a private question for the selected knowledge base."
            for content, extra, message in (
                (b"x" * 4097, {}, "Choose a profile no larger than 4096 bytes."),
                (
                    b"{}",
                    {**private_fields, "intent": "inspect"},
                    "Choose a valid version 1, 2 or 3 aggregate JSON profile",
                ),
                (
                    b'{"unknown":"draft value"}',
                    private_fields,
                    "Choose a valid version 1, 2 or 3 aggregate JSON profile",
                ),
            ):
                with self.subTest(message=message):
                    response = member.post(
                        "/modeles/",
                        {**criteria, **extra, "profile": SimpleUploadedFile("draft.json", content)},
                        HTTP_ACCEPT_LANGUAGE="en",
                    )
                    self.assertContains(response, message, status_code=400)
                    self.assertEqual(
                        reminder in response.context["field_errors"]["profile"],
                        extra == private_fields,
                    )
                    self.assertContains(
                        response,
                        'aria-describedby="profile-error profile-help" aria-invalid="true" autofocus',
                        status_code=400,
                    )
                    for key in ("goal", "format", "annotations", "audience"):
                        self.assertContains(
                            response, f'value="{criteria[key]}" selected', status_code=400
                        )
                    if extra:
                        self.assertContains(
                            response, f'value="{base.pk}" selected', status_code=400
                        )
                    for text in (
                        "DraftModel",
                        "draft.json",
                        "draft question",
                        "draft keywords",
                        "draft value",
                        "unsubmitted private draft",
                    ):
                        self.assertNotContains(response, text, status_code=400)
            http.assert_not_called()
            retrieve.assert_not_called()
            client = http.return_value.__aenter__.return_value
            client.post.return_value = httpx.Response(
                200, json={}, request=httpx.Request("POST", f"{settings.KNOWLEDGE_URL}/recommend")
            )
            retrieve.return_value = {}
            sample = settings.BASE_DIR / "website/static/website/input-profile-example.json"
            with sample.open("rb") as profile:
                corrected = member.post(
                    "/modeles/",
                    {
                        **response.context["submitted"],
                        "private_query": "question after correction",
                        "profile": profile,
                    },
                    HTTP_ACCEPT_LANGUAGE="en",
                )
            self.assertContains(corrected, "Training images")
            self.assertFalse(corrected.context["field_errors"])
            client.post.assert_awaited_once_with(
                f"{settings.KNOWLEDGE_URL}/recommend",
                json={
                    "goal": "classification",
                    "format": "2d",
                    "annotations": "none",
                    "audience": "analyst",
                    "lang": "en",
                    "data_status": "missing",
                    "literature_scope": "local",
                },
                headers={"Prefer": "respond-async"},
            )
            retrieve.assert_called_once_with(
                self.alpha, self.alice, base.pk, "question after correction"
            )

    def test_partition_audit_is_rendered_locally_and_never_sent_to_the_search_service(self):
        member = self.login(self.alice, self.alpha_domain.domain)
        overlaps = {"train_test": 1}
        test_counts = {"cases": 2, "patients": 1, "missing": 1}
        report = {
            "version": 2,
            "images": 3,
            "formats": {"2d": 3, "slide": 0, "volume": 0},
            "dimensions": {"width": [8, 8], "height": [8, 8], "planes": [1, 1]},
            "annotations": {"masks": 3, "image_labels": 0, "instances": 0},
            "misaligned_masks": 0,
            "partitions": {
                "train": {"cases": 3, "patients": 2, "missing": 0},
                "test": test_counts,
            },
            "overlaps": overlaps,
        }
        sent = []

        def responder(req):
            sent.append(json.loads(req.content))
            return httpx.Response(200, json={"catalog_status": "ok"})

        def post_profile():
            return member.post(
                "/modeles/",
                {
                    "goal": "segmentation",
                    "profile": SimpleUploadedFile("summary.json", json.dumps(report).encode()),
                },
                HTTP_ACCEPT_LANGUAGE="en",
            )

        real = httpx.AsyncClient
        with patch(
            "website.catalogue_client.AsyncClient",
            side_effect=lambda **kw: real(transport=httpx.MockTransport(responder), **kw),
        ):
            result = post_profile()
            self.assertContains(result, "Training images · 3")
            self.assertContains(
                result, "Annotation coverage for the selected task · Pixel masks · 3 / 3"
            )
            self.assertNotContains(result, "Identify the labelled subset")
            self.assertNotContains(result, "Check image and mask alignment")
            self.assertNotContains(result, "Split the dataset by image format")
            self.assertContains(result, "Training / Test · 1")
            self.assertContains(result, "Review the shared pseudonyms locally")
            self.assertContains(result, "Some cases lack a pseudonym")
            overlaps["train_test"] = 0
            result = post_profile()
            self.assertContains(result, "No shared pseudonym was found among the values supplied")
            self.assertContains(result, "Some cases lack a pseudonym")
            test_counts.update(patients=0, missing=2)
            result = post_profile()
            self.assertContains(result, "Training / Test · Not available")
            self.assertNotContains(result, "No shared pseudonym")
            self.assertContains(result, "Files were not compared")
            file_overlaps = {"train_test": 1}
            report.update(version=3, file_overlaps=file_overlaps)
            copied = post_profile()
            self.assertContains(copied, "Training / Test · Not available")
            self.assertContains(copied, "Training / Test · 1")
            self.assertContains(copied, "Check the copies locally")
            for language, warning in (
                ("fr", "Vérifiez les copies sur place"),
                ("nl", "Controleer de kopieën lokaal"),
                ("de", "Prüfen Sie die Kopien vor Ort"),
            ):
                with self.subTest(language=language):
                    page = member.post(
                        "/modeles/",
                        {
                            "intent": "inspect",
                            "goal": "segmentation",
                            "profile": SimpleUploadedFile(
                                "summary.json", json.dumps(report).encode()
                            ),
                        },
                        HTTP_ACCEPT_LANGUAGE=language,
                    )
                    self.assertContains(page, warning)
            file_overlaps["train_test"] = 0
            self.assertContains(post_profile(), "No exact copies found")
            file_overlaps["train_test"] = True
            self.assertEqual(post_profile().status_code, 400)
            file_overlaps["train_test"] = 0
            report["patient"] = "private identifier"
            self.assertEqual(post_profile().status_code, 400)
        expected = {
            "goal": "segmentation",
            "lang": "en",
            "format": "2d",
            "annotations": "masks",
            "data_status": "ready",
        }
        self.assertEqual(sent, [expected] * 5)

    def test_pdf_gateway_failures_and_invalid_profile_cannot_start_a_search(self):
        member = self.login(self.alice, self.alpha_domain.domain)
        path = "/modeles/articles/" + "f" * 64 + ".pdf"
        real = httpx.AsyncClient
        replies = iter(
            [
                httpx.Response(404),
                httpx.Response(503),
                httpx.Response(200, content=b"login"),
                httpx.Response(200, content=b"%PDF-oversize"),
                httpx.Response(200, content=b"%PDF-bad"),
            ]
        )
        with (
            patch(
                "website.imaging_views.httpx.AsyncClient",
                side_effect=lambda **kw: real(
                    transport=httpx.MockTransport(lambda req: next(replies)), **kw
                ),
            ),
            patch("website.imaging_views.MAX_ARTICLE_BYTES", 8),
        ):
            for expected in [404, 503, 502, 502, 502]:
                self.assertEqual(member.get(path).status_code, expected)
        with patch("website.catalogue_client.AsyncClient") as http:
            for payload in (
                {"data_status": "ready"},
                {"images": SimpleUploadedFile("file.png", b"data")},
                {
                    "profile": [
                        SimpleUploadedFile("a.json", b"{}"),
                        SimpleUploadedFile("b.json", b"{}"),
                    ]
                },
            ):
                response = member.post("/modeles/", payload, HTTP_ACCEPT_LANGUAGE="en")
                if "data_status" in payload:
                    self.assertContains(response, "Use research descriptors", status_code=400)
                else:
                    self.assertContains(
                        response, "Choose a single aggregate JSON profile file.", status_code=400
                    )
            http.assert_not_called()

    def test_storage_and_idempotent_initialization(self):
        for suffix in ("nii.gz", "dcm"):
            file = SimpleUploadedFile(f"sample.{suffix}", b"img")
            self.assertEqual(storage.pair_uploads([file], [], False)[0][0][1], "." + suffix)
        with patch(
            "website.management.commands.initialize_workshop.client", return_value=self.store
        ):
            call_command("initialize_workshop", email="example@example.test")
            error = ClientError(
                {"ResponseMetadata": {"HTTPStatusCode": 404}, "Error": {"Code": "404"}},
                "HeadBucket",
            )
            self.store.head_bucket.side_effect = error
            call_command("initialize_workshop", email="example@example.test")
            self.store.create_bucket.assert_called_once()
            error.response["ResponseMetadata"]["HTTPStatusCode"] = 403
            with self.assertRaises(ClientError):
                call_command("initialize_workshop", email="example@example.test")
        with patch("website.storage.boto3.client") as make:
            # Exercise the actual SigV4/path-style client constructor.
            self.assertIs(make_object_client().raw, make.return_value)
            self.assertEqual(make.call_args.kwargs["config"].s3, {"addressing_style": "path"})
