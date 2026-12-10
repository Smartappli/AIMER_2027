import os
import tempfile
from pathlib import Path
from unittest import skipUnless
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import httpx
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings

from tools.fixtures.medical_kms import FixtureKMS, PortablePublicOperations, provision

from . import record_keys, workspace_embeddings
from . import workspace_search as search
from .models import KnowledgeBase, KnowledgeDocument
from .tests import HospitalFixtures


@override_settings(WORKSPACE_EMBEDDING_URL="http://local-embedder")
class EmbeddingTests(SimpleTestCase):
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
        with patch.object(httpx, "post", side_effect=embed):
            result = workspace_embeddings.encode(texts, b"key")
            self.assertEqual(batches, [texts[:8], texts[8:]])
            self.assertEqual(result[-1], workspace_embeddings.encode([texts[-1]], b"key")[0])
            self.assertEqual(len({tuple(vector) for vector in result}), len(texts))

    def test_scoped_coordinates_preserve_similarity_and_reject_invalid_responses(self):
        size = workspace_embeddings.DIMENSIONS
        vector = [0.0] * (size - 1) + [1.0]
        request = httpx.Request("POST", "http://local-embedder/api/embed")
        payload = {"model": workspace_embeddings.MODEL, "embeddings": [vector, vector]}
        with patch.object(httpx, "post") as post:
            post.return_value = httpx.Response(200, json=payload, request=request)
            first = workspace_embeddings.encode(["Dog", "chien"], b"first")
            second = workspace_embeddings.encode(["Dog", "chien"], b"second")
            self.assertEqual(sum(a * b for a, b in zip(*first, strict=True)), 1.0)
            self.assertNotEqual(first, second)
            self.assertEqual(post.call_args.args, (str(request.url),))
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
                WORKSPACE_EMBEDDING_URL="http://local-embedder",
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
        with patch("website.imaging_views.httpx.AsyncClient") as factory:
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
                },
            )
            http.post.side_effect = httpx.ConnectError("public catalogue offline")
            partial = self.reader.post("/modeles/", params)
            self.assertContains(partial, "Use twelve slices per synthetic field.")
            self.assertContains(partial, "indisponible")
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
            override_settings(WORKSPACE_EMBEDDING_URL=local_url or "http://local-embedder")
        )
        if not local_url:
            response = httpx.Response(
                200,
                request=httpx.Request("POST", "http://local-embedder/api/embed"),
                json={
                    "model": workspace_embeddings.MODEL,
                    "embeddings": [[1.0] + [0.0] * (workspace_embeddings.DIMENSIONS - 1)],
                },
            )
            self.enterContext(patch.object(httpx, "post", return_value=response))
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
