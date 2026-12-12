import hashlib
import json
import os
import socket
import tempfile
from contextlib import closing
from pathlib import Path
from unittest import skipUnless
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import httpx
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import SimpleTestCase, override_settings
from django.test.utils import CaptureQueriesContext
from pypdfium2 import PdfDocument  # type: ignore[import-untyped]

from tools.fixtures.medical_kms import FixtureKMS, PortablePublicOperations, provision
from tools.fixtures.pdf import two_page_pdf

from . import record_keys, workspace_embeddings, workspace_synthesis
from . import workspace_search as search
from .models import KnowledgeBase, KnowledgeDocument
from .tests import HospitalFixtures


def mock_embedding_api(test):
    client = test.enterContext(patch.object(workspace_embeddings, "Client"))
    api = client.return_value.__enter__.return_value
    api.get.return_value.json.return_value = {
        "models": [{"name": workspace_embeddings.MODEL, "size": 20}]
    }
    return client, api


@override_settings(WORKSPACE_EMBEDDING_URL="http://127.0.0.1:11434")
class EmbeddingTests(SimpleTestCase):
    def setUp(self):
        self.factory, self.api = mock_embedding_api(self)

    @override_settings(
        WORKSPACE_EMBEDDING_URL="https://models.intranet.example:11434",
        WORKSPACE_OLLAMA_NETWORKS="10.24.0.0/24",
    )
    def test_only_a_pinned_local_origin_and_installed_model_receive_text(self):
        private = (0, 0, 0, "", ("10.24.0.7", 11434))
        for forbidden in ("192.0.2.1", "10.25.0.7", "169.254.1.1", "::ffff:192.0.2.1"):
            with (
                self.subTest(address=forbidden),
                patch.object(
                    socket, "getaddrinfo", return_value=[private, (0, 0, 0, "", (forbidden, 11434))]
                ),
                self.assertRaises(ValueError),
            ):
                workspace_embeddings.encode(["passage"], b"test")
        self.api.get.assert_not_called()
        self.api.post.assert_not_called()
        with patch.object(socket, "getaddrinfo", return_value=[private]) as dns:
            self.api.get.return_value.json.return_value = {
                "models": [
                    {"name": workspace_embeddings.MODEL, "size": 20, "remote_host": "example.org"}
                ]
            }
            with self.assertRaises(ValueError):
                workspace_embeddings.encode(["passage"], b"test")
            dns.assert_called_once()
            options = self.factory.call_args.kwargs
            self.assertEqual(str(options["base_url"]), "https://10.24.0.7:11434")
            self.assertEqual(options["headers"]["Host"], "models.intranet.example:11434")
            self.assertFalse(options["trust_env"])
            self.assertFalse(options["follow_redirects"])
            self.api.get.assert_called_once_with(
                "/api/tags", extensions={"sni_hostname": "models.intranet.example"}
            )
            self.api.post.assert_not_called()

    def test_long_documents_keep_passage_order_across_batches(self):
        batches = []

        def embed(url, *, json, **kwargs):
            batch = json["input"]
            batches.append(batch)
            vectors = []
            for passage in batch:
                v = [0.0] * workspace_embeddings.DIMENSIONS
                v[int(passage)] = 1.0
                vectors.append(v)
            return httpx.Response(
                200,
                request=httpx.Request("POST", url),
                json={"model": workspace_embeddings.MODEL, "embeddings": vectors},
            )

        texts = [str(n) for n in range(10)]
        with patch.object(self.api, "post", side_effect=embed):
            result = workspace_embeddings.encode(texts, b"key")
            self.assertEqual(batches, [texts[:8], texts[8:]])
            self.assertEqual(result[-1], workspace_embeddings.encode([texts[-1]], b"key")[0])
            self.assertEqual(len({tuple(vector) for vector in result}), len(texts))

    def test_scoped_coordinates_preserve_similarity_and_reject_invalid_responses(self):
        size = workspace_embeddings.DIMENSIONS
        vector = [0.0] * (size - 1) + [1.0]
        request = httpx.Request("POST", "http://127.0.0.1:11434/api/embed")
        payload = {"model": workspace_embeddings.MODEL, "embeddings": [vector, vector]}
        with patch.object(self.api, "post") as post:
            post.return_value = httpx.Response(200, json=payload, request=request)
            first = workspace_embeddings.encode(["Dog", "chien"], b"first")
            second = workspace_embeddings.encode(["Dog", "chien"], b"second")
            self.assertEqual(sum(a * b for a, b in zip(*first, strict=True)), 1.0)
            self.assertNotEqual(first, second)
            self.assertEqual(post.call_args.args, ("/api/embed",))
            self.assertEqual(
                post.call_args.kwargs["json"],
                {
                    "model": "bge-m3:567m",
                    "input": ["Dog", "chien"],
                    "truncate": False,
                },
            )
            for invalid in (
                {**payload, "model": "other"},
                {**payload, "embeddings": []},
                {**payload, "embeddings": [[1.0], vector]},
                {**payload, "embeddings": [[0.0] * size, vector]},
            ):
                with self.subTest(model=invalid["model"], count=len(invalid["embeddings"])):
                    post.return_value = httpx.Response(200, json=invalid, request=request)
                    with self.assertRaises(ValueError):
                        workspace_embeddings.encode(["Dog", "chien"], b"first")


class CitationSelectionTests(SimpleTestCase):
    @override_settings(WORKSPACE_PDF_SOCKET="isolated-parser")
    def test_isolated_pdf_service_failure_never_decodes_in_the_portal(self):
        from imaging.workshop_ml import private_pdf

        with (
            patch.object(private_pdf, "request", side_effect=OSError),
            patch.object(private_pdf, "extract") as native,
        ):
            with self.assertRaises(search.SourceUnavailable):
                search.pdf_passages(b"%PDF-1.7")
            native.assert_not_called()

    @override_settings(WORKSPACE_PDF_SOCKET="")
    def test_native_pdf_extraction_retains_page_numbers(self):
        rows = search.pdf_passages(two_page_pdf("Synthetic calibration statement."))
        self.assertEqual({page for page, _ in rows}, {1, 2})
        self.assertTrue(any("Synthetic calibration" in text for _, text in rows))

    def test_private_generator_pins_institutional_hostname_and_rejects_mixed_dns(self):
        url = "https://research.intranet.example:11434"
        resolved = [(0, 0, 0, "", ("10.0.0.27", 11434))]
        with patch.object(socket, "getaddrinfo", return_value=resolved):
            target, host, hostname = workspace_synthesis.local_endpoint(url)
            self.assertEqual(str(target), "https://10.0.0.27:11434")
            self.assertEqual(
                (host, hostname), ("research.intranet.example:11434", "research.intranet.example")
            )
            for invalid in (
                "ftp://server",
                url + "/api",
                url + "?auth=token",
                "https://user@server",
            ):
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    workspace_synthesis.local_endpoint(invalid)
            resolved.append((0, 0, 0, "", ("8.8.8.8", 11434)))
            with self.assertRaises(ValueError):
                workspace_synthesis.local_endpoint(url)

    @override_settings(
        WORKSPACE_SYNTHESIS_URL="http://127.0.0.1:11434", WORKSPACE_SYNTHESIS_MODEL="tiny"
    )
    def test_local_generation_failures_and_remote_models_preserve_verbatim_citations(self):
        source = {"text": "Calibration uses six samples.", "page": 2, "version": 4}
        client = httpx.AsyncClient
        for scenario in (
            "timeout",
            "remote",
            "redirect",
            "invalid",
            "incomplete",
            "unsupported",
            "empty",
        ):
            requests = []

            def serve(request):
                requests.append(request)
                if request.url.path == "/api/tags":
                    models = [{"name": "tiny:latest", "size": 20}]
                    if scenario == "remote":
                        models[0]["remote_host"] = "https://example.org"
                    if scenario == "redirect":
                        return httpx.Response(307, headers={"location": "https://example.org/"})
                    return httpx.Response(200, json={"models": models})
                if scenario == "timeout":
                    raise httpx.ReadTimeout("offline")
                if scenario == "incomplete":
                    return httpx.Response(200, json={"done": False, "model": "tiny:latest"})
                if scenario in {"unsupported", "empty"}:
                    rows = (
                        []
                        if scenario == "empty"
                        else [
                            {
                                "text": "Calibration uses 17 samples.",
                                "sources": [{"id": 0, "support": source["text"]}],
                            }
                        ]
                    )
                    return httpx.Response(
                        200,
                        json={
                            "done": True,
                            "model": "tiny:latest",
                            "response": json.dumps({"statements": rows}),
                        },
                    )
                return httpx.Response(
                    200, json={"done": True, "model": "tiny:latest", "response": "invalid"}
                )

            with (
                self.subTest(scenario=scenario),
                patch.object(
                    workspace_synthesis.httpx,
                    "AsyncClient",
                    side_effect=lambda **kw: client(**kw, transport=httpx.MockTransport(serve)),
                ),
            ):
                result = workspace_synthesis.summarize([source])
                self.assertEqual(result["status"], "extractive")
                citation = result["statements"][0]["citations"][0]
                self.assertEqual(
                    (citation["quote"], citation["page"], citation["version"]),
                    (source["text"], 2, 4),
                )
                self.assertEqual(len(requests), 1 if scenario in {"remote", "redirect"} else 2)
        with (
            override_settings(WORKSPACE_SYNTHESIS_URL="https://8.8.8.8"),
            patch.object(workspace_synthesis.httpx, "AsyncClient") as outbound,
        ):
            self.assertEqual(workspace_synthesis.summarize([source])["status"], "extractive")
            outbound.assert_not_called()

    @override_settings(
        WORKSPACE_SYNTHESIS_URL="http://127.0.0.1:11434", WORKSPACE_SYNTHESIS_MODEL="tiny"
    )
    def test_private_review_requires_one_source_and_a_faithful_french_claim(self):
        source = {"text": "Calibration uses six samples.", "page": 2, "version": 4}
        other = {"text": "The protocol describes image acquisition.", "page": 5, "version": 1}
        citation = {"id": 0, "support": source["text"]}
        claim = "La calibration utilise six échantillons."
        endpoint = httpx.Request("POST", "http://127.0.0.1:11434/api/generate")

        def result(data, model="tiny:latest"):
            return httpx.Response(
                200,
                json={"done": True, "model": model, "response": json.dumps(data)},
                request=endpoint,
            )

        verdict = {"language": "fr", "verdict": "entailed"}
        fallback = [
            {"text": s["text"], "citations": [{**s, "quote": s["text"]}]} for s in (source, other)
        ]
        for text, cites, judgment in (
            ("La calibration améliore les mesures.", [citation], None),
            (claim, [citation, {"id": 1, "support": other["text"]}], None),
            (claim, [citation, citation], None),
            (claim, [citation], result({"language": "en", "verdict": "entailed"})),
            (claim, [citation], result({"language": "fr", "verdict": "insufficient"})),
            (claim, [citation], result({"language": "fr", "verdict": "contradicted"})),
            (claim, [citation], result({"language": "fr"})),
            (claim, [citation], result(verdict, model="other")),
            (claim, [citation], httpx.ReadTimeout("verification timed out")),
        ):
            with (
                self.subTest(text=text, cites=cites, judgment=judgment),
                patch.object(workspace_synthesis.httpx, "AsyncClient") as factory,
            ):
                api = AsyncMock()
                factory.return_value.__aenter__.return_value = api
                api.get.return_value = httpx.Response(
                    200, json={"models": [{"name": "tiny:latest", "size": 20}]}, request=endpoint
                )
                draft = result({"statements": [{"text": text, "sources": cites}]})
                api.post.side_effect = [draft] if judgment is None else [draft, judgment]
                self.assertEqual(
                    workspace_synthesis.summarize([source, other]),
                    {"status": "extractive", "statements": fallback},
                )
                self.assertEqual(api.post.await_count, 1 if judgment is None else 2)
                if judgment is not None:
                    payload = api.post.await_args.kwargs["json"]
                    self.assertEqual(
                        json.loads(payload["prompt"]), {"claim": text, "evidence": source["text"]}
                    )

    @override_settings(
        WORKSPACE_SYNTHESIS_URL="http://127.0.0.1:11434", WORKSPACE_SYNTHESIS_MODEL="tiny"
    )
    def test_private_review_keeps_only_the_supported_translation(self):
        sources = [
            {"text": "Calibration uses six samples.", "page": 2},
            {"text": "The protocol describes image acquisition.", "page": 5},
        ]
        claims = [
            "La calibration utilise six échantillons.",
            "Le protocole décrit la segmentation.",
        ]
        rows = [
            {"text": claim, "sources": [{"id": i, "support": source["text"]}]}
            for i, (claim, source) in enumerate(zip(claims, sources, strict=True))
        ]
        with (
            patch.object(workspace_synthesis.httpx, "AsyncClient") as factory,
            patch.object(
                workspace_synthesis,
                "local_generate",
                side_effect=[
                    {"statements": rows},
                    {"language": "fr", "verdict": "entailed"},
                    {"language": "fr", "verdict": "insufficient"},
                ],
            ) as generate,
        ):
            api = AsyncMock()
            api.get.return_value = httpx.Response(
                200,
                json={"models": [{"name": "tiny:latest", "size": 20}]},
                request=httpx.Request("GET", "http://127.0.0.1:11434/api/tags"),
            )
            factory.return_value.__aenter__.return_value = api
            summary = workspace_synthesis.summarize(sources)
        self.assertEqual(
            summary,
            {
                "status": "generated",
                "statements": [
                    {"text": claims[0], "citations": [{**sources[0], "quote": sources[0]["text"]}]}
                ],
            },
        )
        for i, call in enumerate(generate.await_args_list[1:]):
            self.assertIs(call.args[0], api)
            self.assertEqual(call.args[1], "tiny:latest")
            self.assertEqual(
                json.loads(call.args[3]["prompt"]),
                {"claim": claims[i], "evidence": sources[i]["text"]},
            )

    def test_selects_the_matching_sentence_and_keeps_its_original_spelling(self):
        for query, sentence in (
            ("résolution", "La re\u0301solution est mesurée sur la mire."),
            ("microspectroscopi", "Microspectroscopy uses a phantom."),
        ):
            with self.subTest(query=query):
                citation = {"ordinal": 2, "text": "Protocol overview. " + sentence}
                self.assertEqual(
                    search.extract_answer([citation], query), [{**citation, "text": sentence}]
                )


@override_settings(WORKSPACE_QDRANT_URL="", WORKSPACE_EMBEDDING_URL="")
class PrivateKnowledgeTests(HospitalFixtures):
    def setUp(self):
        super().setUp()
        self.alpha.add_user(self.member)
        self.beta.add_user(self.member)
        self.owner = self.login(self.alice, "alpha.localhost")
        self.reader = self.login(self.member, "alpha.localhost")
        self.other = self.login(self.member, "beta.localhost")
        self.third = self.login(self.carol, "gamma.localhost")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name)
        self.enterContext(
            override_settings(
                MEDICAL_KEYRING=str(
                    provision(path, [str(self.alpha.pk), str(self.beta.pk), str(self.gamma.pk)])
                )
            )
        )
        self.enterContext(patch.object(record_keys, "kms_client", return_value=FixtureKMS(path)))
        if os.name == "nt" and not os.getenv("OQS_INSTALL_PATH"):
            self.enterContext(
                patch.object(record_keys, "oqs_backend", return_value=PortablePublicOperations)
            )

    def make_base(self, browser, name, scope, **extra):
        r = browser.post("/modeles/bases/", {"name": name, "scope": scope, **extra})
        self.assertEqual(r.status_code, 302)
        return r["Location"]

    def add(self, browser, url, title, body):
        self.assertEqual(
            browser.post(url, {"action": "add", "title": title, "body": body}).status_code, 302
        )
        return KnowledgeDocument.objects.get(title=title)

    def test_private_generation_cites_current_pdf_and_excludes_other_workspace_text(self):
        url = self.make_base(self.owner, "Controlled protocols", "group", members=[self.member.pk])
        other = self.make_base(self.owner, "Unrelated protocols", "personal")
        self.add(self.owner, other, "Other source", "Calibration samples hidden marker.")
        previous = ""
        for sentence in ("Calibration samples were obsolete.", "Calibration uses six samples."):
            raw = two_page_pdf(sentence)
            reply = self.owner.post(
                url,
                {
                    "action": "add-pdf",
                    "title": "Calibration guide",
                    "pdf": SimpleUploadedFile("guide.pdf", raw, "application/pdf"),
                    "previous": previous,
                },
            )
            self.assertEqual(reply.status_code, 302)
            doc = KnowledgeDocument.objects.get(title="Calibration guide", superseded=False)
            previous = str(doc.pk)
        form = {"action": "search", "query": "samples private-query-marker"}
        client = httpx.AsyncClient
        data_sent = []
        finding = "Six échantillons servent à la calibration."

        def generate(request):
            self.assertEqual(request.url.host, "127.0.0.1")
            if request.url.path == "/api/tags":
                return httpx.Response(200, json={"models": [{"name": "tiny:latest", "size": 20}]})
            data_sent.append(request.content)
            body = json.loads(request.content)
            self.assertEqual(body["model"], "tiny:latest")
            prompt = json.loads(body["prompt"])
            answer: dict
            if len(data_sent) == 1:
                self.assertEqual(
                    prompt, {"language": "fr", "excerpts": [{"id": 0, "text": sentence}]}
                )
                answer = {
                    "statements": [{"text": finding, "sources": [{"id": 0, "support": sentence}]}]
                }
            else:
                self.assertEqual(prompt, {"claim": finding, "evidence": sentence})
                answer = {"language": "fr", "verdict": "entailed"}
            return httpx.Response(
                200, json={"model": "tiny:latest", "done": True, "response": json.dumps(answer)}
            )

        with (
            override_settings(
                WORKSPACE_SYNTHESIS_URL="http://127.0.0.1:11434", WORKSPACE_SYNTHESIS_MODEL="tiny"
            ),
            patch.object(
                workspace_synthesis.httpx,
                "AsyncClient",
                side_effect=lambda **kw: client(**kw, transport=httpx.MockTransport(generate)),
            ),
        ):
            result = self.reader.post(url, form, HTTP_ACCEPT_LANGUAGE="fr")
            self.assertContains(result, finding)
            self.assertEqual(self.other.post(url, form).status_code, 404)
        self.assertEqual(len(data_sent), 2)
        for forbidden in (
            b"private-query-marker",
            b"hidden marker",
            b"obsolete",
            b"Calibration guide",
        ):
            self.assertNotIn(forbidden, b"".join(data_sent))

        if live := os.getenv("KB_PDF_TEST_SYNTHESIS_URL"):
            with override_settings(
                WORKSPACE_SYNTHESIS_URL=live,
                WORKSPACE_SYNTHESIS_MODEL=os.environ["KB_PDF_TEST_SYNTHESIS_MODEL"],
            ):
                result = self.reader.post(url, form)
        summary = result.context["answer"]["synthesis"]
        self.assertEqual(summary["status"], "generated")
        citation = summary["statements"][0]["citations"][0]
        self.assertEqual(
            (citation["quote"], citation["page"], citation["version"]), (sentence, 2, 2)
        )
        link = url + f"sources/{doc.pk}/{doc.pdf_sha256}.pdf"
        self.assertContains(result, link + "#page=2")
        self.assertEqual(b"".join(self.reader.get(link).streaming_content), raw)

    def test_pdf_revisions_keep_citations_on_the_exact_page_and_authorized_original(self):
        url = self.make_base(self.owner, "Controlled protocols", "group", members=[self.member.pk])

        def upload(browser, statement, previous="", *, target=url):
            raw = two_page_pdf(statement)
            reply = browser.post(
                target,
                {
                    "action": "add-pdf",
                    "title": "Calibration guide",
                    "pdf": SimpleUploadedFile("guide.pdf", raw, "application/pdf"),
                    "previous": previous,
                },
            )
            return reply, raw

        with override_settings(
            WORKSPACE_QDRANT_URL=os.getenv("QDRANT_URL", ""),
            WORKSPACE_QDRANT_KEY=os.getenv("QDRANT_API_KEY", ""),
            WORKSPACE_VECTOR_COLLECTION="private_pdf_" + uuid4().hex,
            WORKSPACE_EMBEDDING_URL=os.getenv("KB_PDF_TEST_EMBEDDING_URL", ""),
        ):
            if os.getenv("QDRANT_URL"):
                name = search.settings.WORKSPACE_VECTOR_COLLECTION
                api = self.enterContext(search.vector_client())
                self.addCleanup(api.delete, f"/collections/{name}")
                self.addCleanup(api.delete, f"/collections/{search.embedding_collection()}")
            self.assertEqual(upload(self.reader, "No access.")[0].status_code, 403)
            reply, original = upload(self.owner, "Calibration requires two samples.")
            self.assertEqual(reply.status_code, 302)
            self.assertEqual(
                upload(self.owner, "Calibration requires two samples.")[0].status_code, 302
            )
            doc = KnowledgeDocument.objects.get(title="Calibration guide")
            answer = self.reader.post(url, {"action": "search", "query": "Calibration samples"})
            old_link = url + f"sources/{doc.pk}/{doc.pdf_sha256}.pdf"
            old_notice = url + f"sources/{doc.pk}/"
            self.assertContains(answer, old_link + "#page=2")
            self.assertContains(answer, f'href="{old_notice}"')
            first = answer.context["answer"]["statements"][0]
            self.assertEqual(
                (first["page"], first["version"], first["sha256"], first["text"]),
                (2, 1, hashlib.sha256(original).hexdigest(), "Calibration requires two samples."),
            )
            self.assertNotIn(b"Calibration requires", bytes(doc.sealed))
            self.assertIsNotNone(doc.sealed_pdf)
            self.assertFalse(bytes(doc.sealed_pdf or b"").startswith(b"%PDF-"))
            second, updated = upload(self.owner, "Calibration requires six samples.", str(doc.pk))
            self.assertEqual(second.status_code, 302)
            latest = KnowledgeDocument.objects.get(pdf_version=2)
            self.assertEqual(
                upload(self.owner, "Calibration requires six samples.", str(doc.pk))[0].status_code,
                302,
            )
            self.assertEqual(upload(self.owner, "Stale edit.", str(doc.pk))[0].status_code, 404)
            new_link = url + f"sources/{latest.pk}/{latest.pdf_sha256}.pdf"
            new_notice = url + f"sources/{latest.pk}/"
            result = self.reader.post(url, {"action": "search", "query": "Calibration samples"})
            self.assertContains(result, new_link + "#page=2")
            self.assertContains(result, f'href="{new_notice}"')
            self.assertContains(result, "Calibration guide · v2 · p. 2")
            self.assertNotContains(result, "requires two samples")
            self.assertEqual(
                upload(self.owner, "Calibration requires six samples.", str(latest.pk))[
                    0
                ].status_code,
                302,
            )
            self.assertEqual(KnowledgeDocument.objects.count(), 2)
            with CaptureQueriesContext(connection) as queries:
                previous = self.reader.get(old_notice, HTTP_ACCEPT_LANGUAGE="en")
            self.assertFalse(any('"sealed_pdf"' in query["sql"] for query in queries))
            self.assertContains(previous, "<strong>Superseded version</strong>", html=True)
            self.assertContains(previous, f'href="{old_link}"')
            self.assertContains(previous, f'href="{old_link}#page=2"')
            self.assertNotContains(previous, f'href="{new_link}#page=2"')
            self.assertContains(previous, f'href="{new_notice}"')
            self.assertContains(previous, "Calibration requires two samples.")
            self.assertEqual([v["pk"] for v in previous.context["versions"]], [latest.pk, doc.pk])
            active = self.reader.get(new_notice, HTTP_ACCEPT_LANGUAGE="en")
            self.assertContains(active, "<strong>Current version</strong>", html=True)
            self.assertContains(active, f'href="{old_notice}"')
            self.assertContains(active, "Calibration requires six samples.")
            if os.getenv("QDRANT_URL"):
                self.assertTrue(result.context["answer"]["vectors_ready"])
            if os.getenv("KB_PDF_TEST_EMBEDDING_URL"):
                self.assertTrue(latest.embedding_indexed)
                self.assertTrue(result.context["answer"]["embedding_ready"])
            historical_pdf = b"".join(self.reader.get(old_link).streaming_content)
            self.assertEqual(historical_pdf, original)
            download = self.owner.get(new_link)
            self.assertIn("no-store", download["Cache-Control"])
            self.assertEqual(download["Content-Type"], "application/pdf")
            self.assertEqual(download["Content-Disposition"], 'inline; filename="source-v2.pdf"')
            current_pdf = b"".join(download.streaming_content)
            self.assertEqual(current_pdf, updated)
            current = result.context["answer"]["statements"][0]
            for downloaded, citation in ((historical_pdf, first), (current_pdf, current)):
                with (
                    closing(PdfDocument(downloaded)) as pdf,
                    closing(pdf[citation["page"] - 1]) as page,
                    closing(page.get_textpage()) as text,
                ):
                    self.assertEqual(text.get_text_bounded(), citation["text"])
            with patch.object(search, "unseal", return_value=original):
                self.assertEqual(self.owner.get(new_link).status_code, 503)
            with patch.object(search, "unseal", side_effect=search.SourceUnavailable):
                self.assertEqual(self.owner.get(new_link).status_code, 503)
            alternate = self.make_base(self.owner, "Other base", "tenant")
            self.assertEqual(self.owner.get(old_link.replace(url, alternate)).status_code, 404)
            self.assertEqual(
                upload(self.owner, "Cross-base edit.", str(latest.pk), target=alternate)[
                    0
                ].status_code,
                404,
            )
            self.assertEqual(self.other.get(old_link).status_code, 404)
            self.assertEqual(self.other.get(old_notice).status_code, 404)
            self.assertEqual(
                self.owner.post(
                    url, {"action": "settings", "name": "Controlled protocols"}
                ).status_code,
                302,
            )
            self.assertEqual(self.reader.get(old_link).status_code, 404)
            self.assertEqual(self.reader.get(new_link).status_code, 404)
            self.assertEqual(self.reader.get(old_notice).status_code, 404)
            self.assertEqual(self.reader.get(new_notice).status_code, 404)
            withdrawal = url + f"sources/{latest.pk}/withdraw/"
            preview = self.owner.get(withdrawal, HTTP_ACCEPT_LANGUAGE="en")
            self.assertContains(preview, "All versions in this series will be withdrawn")
            self.assertContains(preview, latest.title)
            self.assertEqual(self.owner.get(old_notice).status_code, 200)
            self.assertEqual(self.owner.get(new_notice).status_code, 200)
            self.assertEqual(self.owner.post(withdrawal).status_code, 302)
            self.assertEqual(self.owner.get(old_link).status_code, 404)
            self.assertEqual(self.owner.get(new_link).status_code, 404)
            self.assertEqual(self.owner.get(old_notice).status_code, 404)
            self.assertEqual(self.owner.get(new_notice).status_code, 404)

    def test_browse_active_source_formats_by_page_without_loading_document_content(self):
        url = self.make_base(self.owner, "Inventory", "group", members=[self.member.pk])
        base = KnowledgeBase.objects.get(name="Inventory")
        other_url = self.make_base(self.owner, "Personal library", "personal")
        private = KnowledgeBase.objects.get(name="Personal library")
        pdfs = KnowledgeDocument.objects.bulk_create(
            [
                KnowledgeDocument(
                    base=base, title="Manual", pdf_version=2, sealed=b"", sealed_pdf=b""
                )
                for _ in range(21)
            ]
        )
        note = base.documents.create(title="Note", sealed=b"")
        for title, collection, removed, replaced in (
            ("Withdrawn file", base, True, False),
            ("Old edition", base, False, True),
            ("Another library", private, False, False),
        ):
            collection.documents.create(
                title=title, pdf_version=1, sealed=b"", withdrawn=removed, superseded=replaced
            )
        with CaptureQueriesContext(connection) as queries:
            page = self.reader.get(
                url, {"format": "pdf", "unused": "unexpected"}, HTTP_ACCEPT_LANGUAGE="en"
            )
        self.assertFalse(
            any('"sealed"' in query["sql"] or '"sealed_pdf"' in query["sql"] for query in queries)
        )
        ordered_ids = sorted(doc.pk for doc in pdfs)
        self.assertEqual([doc.pk for doc in page.context["documents"]], ordered_ids[:20])
        self.assertContains(page, 'href="?format=pdf&amp;page=2#sources"')
        self.assertContains(page, "PDF · v2")
        for hidden in ("Old edition", "Withdrawn file", "Another library"):
            self.assertNotContains(page, hidden)
        second = self.reader.get(url, {"format": "pdf", "page": 2})
        self.assertEqual([doc.pk for doc in second.context["documents"]], ordered_ids[20:])
        self.assertContains(second, 'href="?format=pdf&amp;page=1#sources"')
        text_page = self.reader.get(url, {"format": "text", "page": 2})
        self.assertEqual([doc.pk for doc in text_page.context["documents"]], [note.pk])
        self.assertEqual(self.reader.get(url).context["documents"].paginator.count, 22)
        self.assertEqual(self.reader.get(url, {"format": "arbitrary"}).status_code, 400)
        self.assertEqual(self.reader.get(other_url, {"format": "pdf"}).status_code, 404)
        base.members.remove(self.member)
        self.assertEqual(self.reader.get(url, {"format": "pdf", "page": 2}).status_code, 404)
        empty = self.owner.get(other_url, {"format": "text"}, HTTP_ACCEPT_LANGUAGE="en")
        self.assertContains(empty, "No sources match this format.")

    def test_invalid_inventory_filter_does_not_change_post_actions(self):
        url = self.make_base(self.owner, "Independent forms", "personal")
        self.add(self.owner, url, "Calibration protocol", "Calibration requires two samples.")
        filtered = url + "?format=unknown&page=25"
        invalid = self.owner.get(filtered)
        self.assertEqual(invalid.status_code, 400)
        self.assertContains(
            invalid, f'<form method="post" action="{url}"', count=5, status_code=400
        )

        answer = self.owner.post(filtered, {"action": "search", "query": "Calibration"})
        self.assertContains(answer, "Calibration requires two samples.")
        self.assertFalse(answer.context["source_filter"].errors)
        self.assertEqual(answer.context["documents"].number, 1)
        missing = self.owner.post(filtered, {"action": "search", "query": ""})
        self.assertEqual(missing.status_code, 400)
        self.assertIn("query", missing.context["query"].errors)
        self.assertFalse(missing.context["source_filter"].errors)
        self.assertEqual(self.owner.post(filtered, {"action": "delete-base"}).status_code, 409)

    def test_pdf_history_filters_base_series_format_and_withdrawal(self):
        url = self.make_base(self.owner, "Protocols", "group", members=[self.member.pk])
        other_url = self.make_base(self.owner, "Private protocols", "personal")
        base = KnowledgeBase.objects.get(name="Protocols")
        other_base = KnowledgeBase.objects.get(name="Private protocols")
        raw = two_page_pdf("Reference edition.")
        doc = search.store_pdf(base, "Protocol", raw, search.pdf_passages(raw), None)
        for title, parent, series, version, withdrawn in (
            ("Same identifier in a private base", other_base, doc.pdf_series, 2, False),
            ("Other series", base, uuid4(), 1, False),
            ("Withdrawn edition", base, doc.pdf_series, 3, True),
            ("Text with a series identifier", base, doc.pdf_series, 0, False),
        ):
            KnowledgeDocument.objects.create(
                title=title,
                base=parent,
                sealed=b"",
                pdf_series=series,
                pdf_version=version,
                withdrawn=withdrawn,
            )
        notice = self.reader.get(url + f"sources/{doc.pk}/", HTTP_ACCEPT_LANGUAGE="en")
        self.assertEqual([v["pk"] for v in notice.context["versions"]], [doc.pk])
        self.assertNotContains(notice, "Same identifier in a private base")
        hidden = other_base.documents.get()
        self.assertEqual(self.reader.get(other_url + f"sources/{hidden.pk}/").status_code, 404)
        self.assertEqual(self.reader.get(url + f"sources/{hidden.pk}/").status_code, 404)

        text = self.add(self.owner, url, "Text note", "First paragraph.\n\nSecond paragraph.")
        note_url = url + f"sources/{text.pk}/"
        note = self.reader.get(note_url, HTTP_ACCEPT_LANGUAGE="en")
        for number in (1, 2):
            self.assertContains(note, f'id="passage-{number}"')
            self.assertContains(
                note, f'<a href="{note_url}#passage-{number}">Passage {number}</a>', html=True
            )
        self.assertNotContains(note, "#page=")
        self.assertNotContains(note, "Version history")
        base.documents.filter(pk=doc.pk).update(pdf_series=None)
        legacy = self.reader.get(url + f"sources/{doc.pk}/", HTTP_ACCEPT_LANGUAGE="en")
        self.assertContains(legacy, f'href="{url}sources/{doc.pk}/{doc.pdf_sha256}.pdf"')
        self.assertNotContains(legacy, "Version history")

    def test_pdf_passage_links_use_the_recorded_physical_page(self):
        url = self.make_base(self.owner, "Protocols", "group", members=[self.member.pk])
        base = KnowledgeBase.objects.get(name="Protocols")
        raw = two_page_pdf("Page two with text.", introduction="")
        doc = search.store_pdf(base, "Protocol", raw, search.pdf_passages(raw), None)
        notice_url = url + f"sources/{doc.pk}/"
        pdf_url = notice_url + doc.pdf_sha256 + ".pdf"
        page = self.reader.get(notice_url, HTTP_ACCEPT_LANGUAGE="en")
        self.assertContains(page, f'<a href="{notice_url}#passage-1">Passage 1</a>', html=True)
        self.assertContains(page, f'<a href="{pdf_url}#page=2">PDF page 2</a>', html=True)
        self.assertNotContains(page, "#page=1")
        doc.passages.update(page=None)
        missing = self.reader.get(notice_url, HTTP_ACCEPT_LANGUAGE="en")
        self.assertContains(missing, f'href="{notice_url}#passage-1"')
        self.assertContains(missing, "Page two with text.")
        self.assertContains(missing, "PDF page unavailable")
        self.assertNotContains(missing, "#page=")
        self.assertEqual(self.other.get(notice_url).status_code, 404)

    def test_invalid_pdf_uploads_do_not_enter_the_index(self):
        url = self.make_base(self.owner, "Validated uploads", "personal")
        blank = two_page_pdf("").replace(b"Reference introduction.", b" " * 23)
        for content in (b"<html>not a PDF</html>", b"%PDF-1.6\ninvalid", blank):
            result = self.owner.post(
                url,
                {
                    "action": "add-pdf",
                    "title": "Invalid",
                    "pdf": SimpleUploadedFile("bad.pdf", content),
                },
            )
            self.assertEqual(result.status_code, 400)
            self.assertIn("pdf", result.context["pdf_form"].errors)
        with patch.object(search, "MAX_PDF_BYTES", 16):
            oversized = self.owner.post(
                url,
                {
                    "action": "add-pdf",
                    "title": "Invalid",
                    "pdf": SimpleUploadedFile("large.pdf", blank),
                },
            )
        self.assertIn("pdf", oversized.context["pdf_form"].errors)
        self.assertFalse(KnowledgeDocument.objects.exists())

    def test_group_creation_options_for_tenant_members(self):
        self.alpha.add_user(self.bob)
        self.bob.is_active = False
        self.bob.save(update_fields=["is_active"])
        url = "/modeles/bases/"
        page = self.reader.get(url)
        self.assertContains(page, 'value="personal"')
        self.assertContains(page, 'value="group"')
        self.assertNotContains(page, 'value="tenant"')
        self.assertContains(page, self.alice.email)
        self.assertNotContains(page, self.bob.email)
        self.assertNotContains(page, self.carol.email)
        self.assertContains(self.owner.get(url), 'value="tenant"')
        for user in (self.bob, self.carol):
            with self.subTest(reader=user.email):
                response = self.reader.post(
                    url, {"name": "Invalid readers", "scope": "group", "members": [user.pk]}
                )
                self.assertEqual(response.status_code, 400)
        self.make_base(self.owner, "Group awaiting readers", "group")

    def test_invalid_reader_update_preserves_the_group_name_and_all_grants(self):
        self.alpha.add_user(self.bob)
        url = self.make_base(self.reader, "Original group", "group", members=[self.alice.pk])
        response = self.reader.post(
            url,
            {
                "action": "settings",
                "name": "Changed group",
                "members": [self.bob.pk, self.carol.pk],
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("members", response.context["edit"].errors)
        self.assertContains(response, "<details open>", status_code=400)
        self.assertContains(response, 'href="#id_members"', count=1, status_code=400)
        self.assertContains(response, 'id="id_members"', count=1, status_code=400)
        self.assertContains(response, 'value="Changed group"', status_code=400)
        self.assertContains(response, f'<option value="{self.bob.pk}" selected>', status_code=400)
        base = KnowledgeBase.objects.get(tenant=self.alpha, owner=self.member)
        self.assertEqual(base.name, "Original group")
        self.assertCountEqual(base.members.values_list("pk", flat=True), [self.alice.pk])

    def test_revoking_one_reader_applies_only_to_the_selected_group(self):
        self.alpha.add_user(self.bob)
        bob = self.login(self.bob, "alpha.localhost")
        first = self.make_base(
            self.reader, "First group", "group", members=[self.alice.pk, self.bob.pk]
        )
        second = self.make_base(self.reader, "Second group", "group", members=[self.bob.pk])
        self.assertEqual(bob.get(first).status_code, 200)
        self.assertEqual(bob.get(second).status_code, 200)

        updated = self.reader.post(
            first, {"action": "settings", "name": "First group", "members": [self.alice.pk]}
        )
        self.assertEqual(updated.status_code, 302)
        self.assertEqual(bob.get(first).status_code, 404)
        self.assertEqual(self.owner.get(first).status_code, 200)
        self.assertEqual(bob.get(second).status_code, 200)

    def test_scopes_and_immediate_revocation_across_three_hospitals(self):
        self.alpha.add_user(self.bob)
        creator = self.login(self.bob, "alpha.localhost")
        group = self.make_base(creator, "Alpha readers", "group", members=[self.member.pk])
        shared = self.make_base(self.owner, "Whole institution", "tenant")
        personal = self.make_base(self.reader, "Only my source", "personal")
        self.assertEqual(
            self.reader.post("/modeles/bases/", {"scope": "tenant", "name": "Invalid"}).status_code,
            400,
        )
        self.assertEqual(
            creator.post(
                group, {"action": "settings", "name": "Invalid", "members": [self.carol.pk]}
            ).status_code,
            400,
        )
        self.assertEqual(
            self.owner.post(
                "/modeles/bases/",
                {"scope": "tenant", "name": "Invalid", "members": [self.member.pk]},
            ).status_code,
            400,
        )
        self.assertContains(self.reader.get("/modeles/bases/"), "Whole institution")
        self.assertEqual(self.owner.get(group).status_code, 404)
        self.assertEqual(self.owner.get(personal).status_code, 404)
        for browser in (self.other, self.third):
            for url in (group, shared, personal):
                self.assertEqual(browser.get(url).status_code, 404)
        marker = "A research protocol uses sixteen synthetic calibration fields."
        doc = self.add(
            creator,
            group,
            "Calibration",
            "Background statement. " + marker + "\n\nSecond passage.",
        )
        doc_url = group + f"sources/{doc.pk}/"
        self.assertNotIn(marker.encode(), bytes(doc.sealed))
        self.assertNotIn("calibration", str(doc.passages.first().terms))
        self.assertContains(self.reader.get(doc_url), marker)
        self.assertEqual(
            self.reader.post(group, {"action": "settings", "name": "Reader edit"}).status_code,
            403,
        )
        self.assertEqual(
            self.reader.post(
                group, {"action": "add", "title": "forged", "body": "data"}
            ).status_code,
            403,
        )
        self.assertEqual(self.reader.post(doc_url + "withdraw/").status_code, 403)
        self.assertEqual(self.other.get(doc_url).status_code, 404)
        private = self.add(
            self.reader, personal, "Researcher's finding", "Private-marker parallel calibration."
        )
        foreign = self.add(
            self.third,
            self.make_base(self.third, "Gamma-local", "tenant"),
            "Gamma-only",
            "Other-site calibration.",
        )
        wrong = [foreign.passages.first().pk, private.passages.first().pk]
        original_base = doc.base
        doc.base = private.base
        with self.assertRaises(search.SourceUnavailable):
            search.read_document(doc)
        doc.base = original_base
        with patch.object(search, "nearest", return_value=(wrong, True)):
            response = self.reader.post(group, {"action": "search", "query": "calibration fields"})
        self.assertContains(response, marker)
        self.assertNotContains(response, "Private-marker")
        self.assertNotContains(response, "Other-site")
        self.assertContains(response, doc_url + "#passage-1")
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(self.reader.get(personal + f"sources/{doc.pk}/").status_code, 404)
        self.assertEqual(
            creator.post(group, {"action": "settings", "name": "Edited group"}).status_code, 302
        )
        self.assertEqual(self.reader.get(doc_url).status_code, 404)
        self.assertEqual(
            self.reader.post(group, {"action": "search", "query": "calibration"}).status_code, 404
        )
        self.assertEqual(self.reader.get(shared).status_code, 200)
        self.assertNotContains(self.reader.get("/modeles/bases/"), "Edited group")
        self.assertEqual(
            creator.post(
                group,
                {
                    "action": "settings",
                    "name": "Edited group",
                    "scope": "tenant",
                    "members": [self.member.pk],
                },
            ).status_code,
            302,
        )
        self.assertEqual(self.reader.get(doc_url).status_code, 200)
        self.assertEqual(self.owner.get(group).status_code, 404)
        self.assertEqual(self.owner.post(f"/membres/{self.member.pk}/retirer/").status_code, 302)
        self.alpha.add_user(self.member)
        returning = self.login(self.member, "alpha.localhost")
        self.assertEqual(returning.get(doc_url).status_code, 404)
        self.assertEqual(returning.get(personal).status_code, 200)

    def test_hybrid_search_combines_ranks_and_cites_only_passages_in_the_selected_base(self):
        url = self.make_base(self.reader, "Measurements", "personal")
        doc = self.add(
            self.reader,
            url,
            "Observations",
            "Baseline sensor protocol.\n\nBaseline sensor alignment.\n\nInstrument drift."
            "\n\nReference measurements.",
        )
        doc.embedding_indexed = True
        doc.save(update_fields=["embedding_indexed"])
        passages = dict(doc.passages.values_list("ordinal", "pk"))
        other_url = self.make_base(self.reader, "Separate collection", "personal")
        other_doc = self.add(self.reader, other_url, "Other source", "Separate measurements.")
        with (
            override_settings(
                WORKSPACE_QDRANT_URL="http://qdrant",
                WORKSPACE_EMBEDDING_URL="http://127.0.0.1:11434",
            ),
            patch.object(search, "nearest", return_value=([passages[3], passages[2]], True)),
            patch.object(
                search,
                "semantic_nearest",
                return_value=(
                    [passages[4], passages[2], other_doc.passages.get().pk, uuid4()],
                    True,
                ),
            ),
            patch.object(search, "read_document", wraps=search.read_document) as decrypt,
        ):
            result = search.retrieve(
                self.alpha, self.member, doc.base_id, "baseline sensor protocol"
            )

        self.assertTrue(result["embedding_ready"])
        citations = [
            (citation["document"], citation["ordinal"]) for citation in result["citations"]
        ]
        self.assertEqual(citations[0], (doc.pk, 2))
        self.assertCountEqual(citations, [(doc.pk, n) for n in range(1, 5)])
        decrypt.assert_called_once_with(doc)

    def test_private_question_stays_local_and_grounded_on_an_exact_sentence(self):
        url = self.make_base(self.reader, "My research", "personal")
        doc = self.add(
            self.reader,
            url,
            "Slicing",
            "Methods summary. Use twelve slices per synthetic field.\n\nRead the following protocol.",
        )
        http = AsyncMock()
        http.post.return_value = httpx.Response(
            200,
            json={"matches": [], "guidance": "Public guidance"},
            request=httpx.Request("POST", "http://knowledge/recommend"),
        )
        params = {
            "base": str(doc.base_id),
            "private_query": "twelve slices",
            "goal": "segmentation",
            "format": "2d",
            "public_query": "sensitive unpublished protocol",
            "model": "private",
            "q": "confidential draft",
            "annotations": "masks",
            "audience": "researcher",
        }
        with patch("website.catalogue_client.AsyncClient") as factory:
            factory.return_value.__aenter__.return_value = http
            r = self.reader.post("/modeles/", params)
            self.assertContains(r, "Use twelve slices per synthetic field.")
            self.assertEqual(
                r.context["workspace_answer"]["statements"][0]["text"],
                "Use twelve slices per synthetic field.",
            )
            self.assertEqual(
                http.post.await_args.kwargs["json"],
                {
                    "format": "2d",
                    "lang": "fr",
                    "goal": "segmentation",
                    "annotations": "masks",
                    "audience": "researcher",
                    "literature_scope": "local",
                },
            )
            http.post.side_effect = [
                httpx.ConnectError("public catalogue offline"),
                httpx.Response(
                    200, json={"pdf_synthesis": None}, request=http.post.return_value.request
                ),
            ]
            for failure in ("offline", "invalid recommendation"):
                with self.subTest(failure=failure):
                    partial = self.reader.post("/modeles/", params)
                    self.assertContains(partial, "Use twelve slices per synthetic field.")
                    self.assertContains(partial, "indisponible")
                    self.assertFalse(partial.context["generation_ticket"])
            http.post.reset_mock()
            self.assertEqual(self.other.post("/modeles/", params).status_code, 404)
            self.assertEqual(self.reader.get("/modeles/", params).status_code, 400)
            self.assertEqual(
                self.reader.post("/modeles/", {**params, "base": "invalid"}).status_code, 400
            )
            self.assertEqual(
                self.reader.post("/modeles/", {**params, "private_query": ""}).status_code, 400
            )
            http.post.assert_not_awaited()
        no_hits = self.reader.post(url, {"action": "search", "query": "unrelatedxyz"})
        self.assertEqual(no_hits.context["answer"]["statements"], [])
        with patch.object(record_keys.KeyService, "verify", return_value=False):
            self.assertEqual(
                self.reader.post(url, {"action": "search", "query": "twelve"}).status_code, 503
            )
            self.assertEqual(self.reader.get(url + f"sources/{doc.pk}/").status_code, 503)
            self.assertEqual(self.reader.post("/modeles/", params).status_code, 503)

    def test_catalogue_identifies_private_search_errors_and_keeps_structured_choices(self):
        base = KnowledgeBase.objects.create(
            tenant=self.alpha, owner=self.member, scope="personal", name="My research"
        )
        choices = {
            "goal": "count",
            "format": "slide",
            "annotations": "instances",
            "audience": "analyst",
        }
        fields = {
            **choices,
            "q": "unsubmitted draft question",
            "model": "unsubmitted-draft-model",
            "public_query": "unsubmitted public topic",
        }
        lang = {"HTTP_ACCEPT_LANGUAGE": "en"}
        cases = (
            ("", "unsubmitted private question", "base-error", "Select a knowledge base, then"),
            (str(base.pk), "   ", "private-question-error", "Enter a private question for"),
            (str(base.pk), "x" * 161, "private-question-error", "Shorten your private question"),
        )
        with (
            patch("website.catalogue_client.AsyncClient") as http,
            patch.object(search, "retrieve") as retrieve,
        ):
            for base_id, question, target, correction in cases:
                with self.subTest(target=target, correction=correction):
                    response = self.reader.post(
                        "/modeles/", {**fields, "base": base_id, "private_query": question}, **lang
                    )
                    self.assertContains(
                        response, f'id="{target}" class="error">{correction}', status_code=400
                    )
                    self.assertContains(
                        response,
                        f'aria-describedby="{target} private-search-help" aria-invalid="true" autofocus',
                        count=1,
                        status_code=400,
                    )
                    self.assertEqual(response.context["submitted"], {**choices, "base": base_id})
                    for value in (*choices.values(), base_id):
                        if value:
                            self.assertContains(
                                response, f'value="{value}" selected', status_code=400
                            )
                    self.assertNotContains(response, "unsubmitted", status_code=400)
                    self.assertNotContains(response, "x" * 161, status_code=400)
                    self.assertNotContains(
                        response, "Select the profile file again", status_code=400
                    )

            attached = self.reader.post(
                "/modeles/",
                {"base": str(base.pk), "profile": SimpleUploadedFile("unsubmitted.json", b"{}")},
                **lang,
            )
            self.assertContains(attached, "Select the profile file again", status_code=400)
            self.assertNotContains(attached, "unsubmitted.json", status_code=400)
            unavailable = self.other.post(
                "/modeles/", {**fields, "private_query": "unsubmitted"}, **lang
            )
            self.assertContains(
                unavailable, "You do not have access to a private knowledge base", status_code=400
            )
            self.assertContains(
                unavailable, 'role="alert" tabindex="-1" autofocus', status_code=400
            )
            self.assertNotContains(unavailable, 'name="private_query"', status_code=400)
            self.assertNotContains(unavailable, "unsubmitted", status_code=400)
            self.assertEqual(self.other.post("/modeles/", {"base": str(base.pk)}).status_code, 404)
            self.assertEqual(self.owner.post("/modeles/", {"base": str(base.pk)}).status_code, 404)
            self.assertEqual(self.reader.get("/modeles/", {"base": str(base.pk)}).status_code, 400)
            http.assert_not_called()
            retrieve.assert_not_called()

            question = "x" * 160
            http.return_value.__aenter__.return_value.post.return_value = httpx.Response(
                200, json={}, request=httpx.Request("POST", "http://knowledge/recommend")
            )
            retrieve.return_value = {}
            corrected = self.reader.post(
                "/modeles/", {**fields, "base": str(base.pk), "private_query": question}, **lang
            )
            self.assertEqual(corrected.status_code, 200)
            self.assertFalse(corrected.context["field_errors"])
            http.return_value.__aenter__.return_value.post.assert_awaited_once_with(
                f"{settings.KNOWLEDGE_URL}/recommend",
                json={**choices, "lang": "en", "literature_scope": "local"},
                headers={"Prefer": "respond-async"},
            )
            retrieve.assert_called_once_with(self.alpha, self.member, base.pk, question)

    def test_source_withdrawal_preview_is_read_only_and_rechecks_management(self):
        url = self.make_base(self.owner, "Working library", "group", members=[self.member.pk])
        doc = self.add(self.owner, url, "Research note", "Original research passage.")
        withdrawal = url + f"sources/{doc.pk}/withdraw/"
        lang = {"HTTP_ACCEPT_LANGUAGE": "en"}
        self.assertContains(self.owner.get(url, **lang), f'href="{withdrawal}"')
        self.assertNotContains(self.reader.get(url, **lang), withdrawal)
        preview = self.owner.get(withdrawal, **lang)
        self.assertContains(preview, "This source will be withdrawn")
        self.assertContains(preview, doc.title)
        self.assertContains(preview, f'<a href="{url}">Cancel</a>', html=True)
        filtered = self.owner.get(
            withdrawal, {"format": "text", "page": "2", "query": "private words"}
        )
        self.assertEqual(filtered.context["inventory_url"], f"{url}?format=text&page=2#sources")
        malformed = self.owner.get(withdrawal, {"page": "unknown", "next": "/elsewhere/"})
        self.assertEqual(malformed.context["inventory_url"], url)
        self.assertContains(preview, "csrfmiddlewaretoken")
        self.assertIn("no-store", preview["Cache-Control"])
        self.assertContains(self.owner.get(url, **lang), doc.title)
        self.assertEqual(self.reader.get(withdrawal).status_code, 403)
        self.assertEqual(self.other.get(withdrawal).status_code, 404)
        self.assertEqual(self.other.post(withdrawal).status_code, 404)
        self.assertEqual(self.owner.put(withdrawal).status_code, 405)
        # Ownership changes between the preview and the submission.
        doc.base.members.add(self.alice)
        KnowledgeBase.objects.filter(pk=doc.base_id).update(owner=self.member)
        self.assertEqual(self.owner.post(withdrawal).status_code, 403)
        self.assertContains(
            self.reader.get(url + f"sources/{doc.pk}/"), "Original research passage."
        )

    def test_source_withdrawal_outage_and_form_limits(self):
        base = self.make_base(self.owner, "Withdrawing", "tenant")
        self.assertEqual(
            self.owner.post(
                base, {"action": "add", "title": "Too many", "body": "z\n\n" * 70}
            ).status_code,
            400,
        )
        self.assertEqual(self.owner.post(base, {"action": "settings", "name": ""}).status_code, 400)
        self.assertEqual(self.owner.post(base, {"action": "search", "query": ""}).status_code, 400)
        self.assertEqual(self.owner.post(base, {"action": "unknown"}).status_code, 400)
        with override_settings(MEDICAL_KEYRING=""):
            self.assertEqual(
                self.owner.post(
                    base, {"action": "add", "title": "Unavailable", "body": "private"}
                ).status_code,
                503,
            )
        self.assertFalse(KnowledgeDocument.objects.exists())
        doc = self.add(
            self.owner, base, "Long reference", "x" * 901 + " followed by several words " * 40
        )
        self.assertTrue(all(0 < len(p) <= 850 for p in search.read_document(doc)))
        self.assertEqual(self.owner.post(base, {"action": "delete-base"}).status_code, 409)
        self.assertEqual(self.owner.post(base + f"sources/{doc.pk}/withdraw/").status_code, 302)
        doc.refresh_from_db()
        self.assertTrue(doc.withdrawn)
        self.assertFalse(bytes(doc.sealed) or doc.passages.exists())
        self.assertEqual(self.owner.get(base + f"sources/{doc.pk}/").status_code, 404)
        with self.assertRaises(CommandError):
            call_command("sync_workspace_knowledge", "--rebuild")
        empty = self.make_base(self.owner, "Temporary", "tenant")
        self.assertEqual(self.owner.post(empty, {"action": "delete-base"}).status_code, 302)
        self.assertEqual(self.owner.get(empty).status_code, 404)

    @skipUnless(
        os.getenv("QDRANT_URL") and os.getenv("QDRANT_API_KEY"),
        "Qdrant integration service required",
    )
    def test_semantic_backfill_fallback_revocation_and_withdrawal(self):
        collection = "aimer_workspace_test_" + uuid4().hex
        self.enterContext(
            override_settings(
                WORKSPACE_QDRANT_URL=os.environ["QDRANT_URL"],
                WORKSPACE_QDRANT_KEY=os.environ["QDRANT_API_KEY"],
                WORKSPACE_VECTOR_COLLECTION=collection,
            )
        )
        collections = (collection, search.embedding_collection())

        def cleanup():
            with search.vector_client() as api:
                for name in collections:
                    api.delete("/collections/" + name)

        self.addCleanup(cleanup)
        group = self.make_base(self.reader, "Animals", "group", members=[self.alice.pk])
        doc = self.add(self.reader, group, "Dog", "Dog.")

        def lookup(question):
            return search.retrieve(self.alpha, self.alice, doc.base_id, question)

        self.assertTrue(doc.indexed)
        self.assertFalse(doc.embedding_indexed)
        self.assertEqual(lookup("chien")["citations"], [])
        local_url = os.getenv("WORKSPACE_TEST_EMBEDDING_URL")
        self.enterContext(
            override_settings(WORKSPACE_EMBEDDING_URL=local_url or "http://127.0.0.1:11434")
        )
        if not local_url:
            response = httpx.Response(
                200,
                request=httpx.Request("POST", "http://127.0.0.1:11434/api/embed"),
                json={
                    "model": workspace_embeddings.MODEL,
                    "embeddings": [[1.0] + [0.0] * (workspace_embeddings.DIMENSIONS - 1)],
                },
            )
            _, embed_api = mock_embedding_api(self)
            embed_api.post.return_value = response
        with patch.object(
            workspace_embeddings, "encode", side_effect=httpx.ConnectError("offline")
        ):
            foreign = self.add(
                self.other,
                self.make_base(self.other, "Beta animals", "personal"),
                "Another dog",
                "Dog.",
            )
            self.assertTrue(foreign.indexed)
            self.assertFalse(foreign.embedding_indexed)
            with self.assertRaises(CommandError):
                call_command("sync_workspace_knowledge")
            self.assertEqual(lookup("Dog")["citations"][0]["document"], doc.pk)
        call_command("sync_workspace_knowledge")
        doc.refresh_from_db()
        self.assertTrue(doc.embedding_indexed)
        result = lookup("chien")
        self.assertTrue(result["embedding_ready"])
        self.assertEqual([c["document"] for c in result["citations"]], [doc.pk])
        with patch.object(
            workspace_embeddings, "encode", side_effect=httpx.ConnectError("offline")
        ):
            fallback = lookup("Dog")
            self.assertFalse(fallback["embedding_ready"])
            self.assertTrue(fallback["vectors_ready"])
            self.assertEqual(fallback["citations"][0]["document"], doc.pk)
        self.reader.post(group, {"action": "settings", "name": "Animals"})
        with patch.object(
            workspace_embeddings, "encode", side_effect=AssertionError("Revoked access")
        ):
            self.assertEqual(
                self.owner.post(group, {"action": "search", "query": "chien"}).status_code, 404
            )
        with override_settings(WORKSPACE_EMBEDDING_URL=""):
            self.assertEqual(
                self.reader.post(group + f"sources/{doc.pk}/withdraw/").status_code, 302
            )
        with search.vector_client() as api:
            for name in collections:
                count = api.post(
                    "/collections/" + name + "/points/count",
                    json={"exact": True, "filter": search.point_filter(doc.base, doc.pk)},
                )
                self.assertEqual(count.json()["result"]["count"], 0)

    @skipUnless(
        os.getenv("QDRANT_URL") and os.getenv("QDRANT_API_KEY"),
        "Qdrant integration service required",
    )
    def test_real_qdrant_filtered_ranking_index_recovery_and_purge(self):
        name = "aimer_workspace_test_" + uuid4().hex
        self.enterContext(
            override_settings(
                WORKSPACE_QDRANT_URL=os.environ["QDRANT_URL"],
                WORKSPACE_QDRANT_KEY=os.environ["QDRANT_API_KEY"],
                WORKSPACE_VECTOR_COLLECTION=name,
            )
        )

        def clean():
            with search.vector_client() as api:
                api.delete("/collections/" + name)

        self.addCleanup(clean)
        base = self.make_base(self.owner, "Alpha vector", "tenant")
        other = self.make_base(self.third, "Gamma vector", "tenant")
        doc = self.add(
            self.owner, base, "Scope A", "Microspectroscopy validation uses phantom references."
        )
        foreign = self.add(self.third, other, "Scope G", "Microspectroscopy must stay at Gamma.")
        self.assertTrue(doc.indexed and foreign.indexed)
        self.assertTrue(search.sync_document(doc.pk))
        typo = "microspectroscopi"
        result = search.retrieve(self.alpha, self.alice, doc.base_id, typo)
        self.assertTrue(result["vectors_ready"])
        self.assertEqual([x["document"] for x in result["citations"]], [doc.pk])
        with search.vector_client() as api:
            response = api.post(
                "/collections/" + name + "/points/scroll", json={"with_payload": True}
            )
            self.assertNotIn("Microspectroscopy", response.text)
        with patch.object(search, "vector_client", side_effect=httpx.ConnectError("unavailable")):
            fallback = search.retrieve(self.alpha, self.alice, doc.base_id, "validation")
            self.assertFalse(fallback["vectors_ready"])
            self.assertEqual(fallback["citations"][0]["document"], doc.pk)
            self.owner.post(base + f"sources/{doc.pk}/withdraw/")
        self.assertEqual(
            search.retrieve(self.alpha, self.alice, doc.base_id, typo)["citations"], []
        )
        call_command("sync_workspace_knowledge", "--rebuild")
        self.assertFalse(KnowledgeDocument.objects.filter(pk=doc.pk).exists())
        self.assertTrue(search.sync_document(doc.pk))
        with search.vector_client() as api:
            count = api.post(
                "/collections/" + name + "/points/count",
                json={"exact": True, "filter": search.point_filter(doc.base)},
            )
            self.assertEqual(count.json()["result"]["count"], 0)
        self.assertEqual(self.owner.post(base, {"action": "delete-base"}).status_code, 302)
