import asyncio
import copy
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
import requests
from kb_fixtures import CASES, start, synthetic
from starlette.testclient import TestClient

from workshop_ml import agents, evidence, graph, guardrails, knowledge, literature, terminology


class ResearchGuardTests(unittest.TestCase):
    def setUp(self):
        self.api = TestClient(knowledge.app)

    def test_invalid_inputs_never_reach_a_tool_or_trace(self):
        with (
            patch.object(knowledge, "trace_config") as trace,
            patch.object(knowledge, "compare") as compare,
        ):
            for params in (
                {"public_query": "study@example.test"},
                {"public_query": "abc＠example.test"},
                {"public_query": "12345678901"},
                {"public_query": "nuclei\u200b"},
                {"public_query": "patient ID 123"},
                {"public_query": ["segmentation"]},
                {"model": "x" * 81},
                {"model": "Jane Doe"},
                {"format": "text"},
                {"lang": "es"},
                {"annotations": "private text"},
                {"audience": "unknown role"},
                {"goal": "count", "hospital": "site"},
                None,
                ["count"],
            ):
                with self.subTest(params=params):
                    result = self.api.post(
                        "/recommend",
                        content=json.dumps(params),
                        headers={"Content-Type": "application/json"},
                    )
                    self.assertEqual(result.status_code, 400)
                    self.assertEqual(result.json(), {"error": "Invalid research descriptor"})
            for path in ("/recommend?goal=count&goal=segmentation", "/retrieve?q=" + "x" * 2100):
                self.assertEqual(self.api.get(path).status_code, 400)
            for raw in ('{"q":"one","q":"two"}', "x" * 2049, "{"):
                self.assertEqual(
                    self.api.post(
                        "/retrieve", content=raw, headers={"content-type": "application/json"}
                    ).status_code,
                    400,
                )
            self.assertEqual(
                self.api.post("/review-packet", json={"q": "date de naissance"}).status_code, 400
            )
            self.assertEqual(self.api.post("/recommend", data={"goal": "count"}).status_code, 400)
            self.assertEqual(self.api.post("/recommend?goal=count", json={}).status_code, 400)
            trace.assert_not_called()
            compare.assert_not_called()

    def test_public_agents_only_use_approved_words_and_source_specific_retries(self):
        for agent, source, expanded in (
            (agents.arxiv_agent, "arxiv", 'abs:"polyp" OR abs:"segmentation"'),
            (
                agents.pubmed_agent,
                "pubmed",
                '"polyp"[Title/Abstract] OR "segmentation"[Title/Abstract]',
            ),
        ):
            empty = {"status": "ok", "source": source, "publications": []}
            hit = {"status": "ok", "source": source, "publications": [{"id": "1505.04597"}]}
            with patch.object(literature, "search_source", new_callable=AsyncMock) as fetch:
                restricted = asyncio.run(agent.ainvoke("polyp private-cohort-alias"))
                self.assertEqual(restricted["status"], "local_only")
                self.assertEqual(restricted["attempts"], [])
                fetch.assert_not_awaited()
                fetch.side_effect = [empty, hit]
                result = asyncio.run(agent.ainvoke("Polyp Segmentation"))
                self.assertEqual(result["publications"], hit["publications"])
                self.assertEqual(result["limit"], 4)
                self.assertEqual(
                    result["attempts"],
                    [
                        {
                            "strategy": strategy,
                            "query": query,
                            "filters": [],
                            "status": "ok",
                            "count": count,
                        }
                        for strategy, query, count in (
                            ("precise", expanded.replace(" OR ", " AND "), 0),
                            ("broadened", expanded, 1),
                        )
                    ],
                )
                self.assertEqual(
                    [x.args for x in fetch.await_args_list],
                    [(source, expanded.replace(" OR ", " AND ")), (source, expanded)],
                )
            with patch.object(literature, "search_source", side_effect=[empty, TimeoutError]):
                interrupted = asyncio.run(agent.ainvoke("medical image"))
                self.assertEqual(interrupted["status"], "unavailable")
                precise, pending = interrupted["attempts"]
                self.assertEqual((precise["status"], precise["count"]), ("ok", 0))
                self.assertEqual(pending["status"], "unavailable")
                self.assertNotIn("count", pending)
        self.assertFalse(guardrails.public_topic("polyp " * 17))
        with (
            patch.object(
                knowledge,
                "lookup",
                return_value=(
                    [],
                    {"graph_status": "not_requested", "vector_status": "not_requested"},
                ),
            ),
            patch.dict(os.environ, {"LITERATURE_LIVE": "1"}),
            patch.object(literature, "search_source", new_callable=AsyncMock) as fetch,
        ):
            data = self.api.post("/recommend", json={"public_query": "private-cohort-alias"}).json()
            self.assertTrue(all(s["status"] == "local_only" for s in data["literature"]))
            self.assertNotIn("private-cohort-alias", str(data))
            fetch.assert_not_awaited()

    def test_default_provider_queries_match_the_arxiv_search_and_pubmed_esearch(self):
        searches = []
        requests_seen = []

        def arxiv_results(search):
            searches.append(search)
            return []

        def pubmed_response(request):
            requests_seen.append(request.url.params)
            if "esearch" in request.url.path:
                return httpx.Response(200, json={"esearchresult": {"idlist": ["123"]}})
            return httpx.Response(
                200,
                text="<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>123</PMID>"
                "<Article><ArticleTitle>Example</ArticleTitle></Article></MedlineCitation>"
                "</PubmedArticle></PubmedArticleSet>",
            )

        literature.citations.cache_clear()
        self.addCleanup(literature.citations.cache_clear)
        with patch.object(literature.arxiv_client(), "results", side_effect=arxiv_results):
            result = asyncio.run(agents.arxiv_agent.ainvoke("polyp segmentation"))
        self.assertEqual(len(searches), 2)
        for search, attempt in zip(searches, result["attempts"], strict=True):
            self.assertEqual(search.query, attempt["query"])
            self.assertEqual(search.max_results, result["limit"])
        with patch.object(
            httpx,
            "Client",
            return_value=httpx.Client(transport=httpx.MockTransport(pubmed_response)),
        ):
            result = asyncio.run(agents.pubmed_agent.ainvoke("polyp segmentation"))
        esearch, efetch = requests_seen
        (attempt,) = result["attempts"]
        self.assertEqual((attempt["strategy"], attempt["count"]), ("precise", 1))
        self.assertEqual(attempt["query"], esearch["term"])
        self.assertEqual(str(result["limit"]), esearch["retmax"])
        self.assertEqual(efetch["id"], "123")

    def test_public_transports_bound_the_feed_before_parsing(self):
        response = requests.Response()
        response.status_code = 200
        response._content = b"public feed"
        response._content_consumed = True
        with patch.object(literature.HTTPAdapter, "send", return_value=response):
            adapter = literature.TimedAdapter()
            self.assertEqual(adapter.send(None).content, b"public feed")
            with patch.object(literature, "MAX_FEED_BYTES", 4), self.assertRaises(ValueError):
                adapter.send(None)
        document = b"<PubmedArticleSet/>"

        def send(request):
            if "esearch" in request.url.path:
                return httpx.Response(200, json={"esearchresult": {"idlist": ["123"]}})
            return httpx.Response(200, content=document)

        with (
            patch.object(literature, "MAX_FEED_BYTES", len(document) - 1),
            patch.object(
                literature.httpx,
                "Client",
                return_value=httpx.Client(transport=httpx.MockTransport(send)),
            ),
            self.assertRaises(ValueError),
        ):
            list(literature.PublicPubMed().lazy_load("microscopy"))

    def test_arxiv_atom_first_submission_and_revision_dates_stay_distinct(self):
        response = requests.Response()
        response.status_code = 200
        response._content = b"""<feed xmlns="http://www.w3.org/2005/Atom"
            xmlns:arxiv="http://arxiv.org/schemas/atom">
            <entry><id>https://arxiv.org/abs/2401.12345v3</id>
            <published>2024-01-03T11:00:00Z</published><updated>2025-02-04T15:00:00Z</updated>
            <title>Segmentation study</title><summary>Test abstract.</summary>
            <author><name>Example author</name></author><arxiv:doi>10.1234/example</arxiv:doi>
            </entry></feed>"""
        client = literature.arxiv.Client(delay_seconds=0, num_retries=0)
        literature.citations.cache_clear()
        self.addCleanup(literature.citations.cache_clear)
        with (
            patch.object(literature, "arxiv_client", return_value=client),
            patch.object(client._session, "get", return_value=response) as get,
        ):
            for recent in (False, True):
                (paper,) = literature.citations("arxiv", 'abs:"segmentation"', 1, recent=recent)
                self.assertEqual(paper["id"], "2401.12345")
                self.assertEqual(paper["published"], "2024-01-03")
                self.assertEqual(paper["first_submitted"], "2024-01-03")
                self.assertEqual(paper["updated"], "2025-02-04")
                self.assertEqual(paper["revision"], "v3")
                self.assertEqual(paper["revision_url"], "https://arxiv.org/abs/2401.12345v3")
                if recent:
                    self.assertEqual(paper["doi"], "10.1234/example")
                    self.assertIn("sortBy=lastUpdatedDate", get.call_args.args[0])
                else:
                    self.assertIn("sortBy=relevance", get.call_args.args[0])

    def test_output_is_bound_to_the_exact_model_study_and_versioned_passages(self):
        key = ("smp", "unet", "2006.11392", "colondb")
        card = evidence.approved_cards()[key]
        base = {"library": "smp", "model": "unet", "source": "catalogue", "references": []}
        ref = {
            "id": key[2],
            "title": "PraNet",
            "url": "https://invalid.example",
            "source": "catalogue",
            "relation": "evaluation-study",
            "abstract": "study@example.test",
            "extra_private": "hidden",
            "studies": [card],
        }
        base["references"] = [ref, {"id": "https://invalid.example", "title": "Other"}]
        clean = guardrails.output_candidate(base)
        self.assertEqual(len(clean["references"]), 1)
        result = clean["references"][0]
        self.assertNotIn("extra_private", result)
        self.assertNotIn("invalid.example", str(result))
        self.assertFalse(result["abstract"])
        self.assertTrue(result["studies"][0]["reviewed"])
        discovery = {
            "source": "arxiv",
            "status": "ok",
            "publications": [{"id": key[2]}, {"id": "1505.04597"}],
        }
        audited = agents.audit({"matches": [base], "literature": [discovery]})["matches"][0]
        self.assertEqual([r["id"] for r in audited["references"]], [key[2]])
        self.assertEqual(audited["references"][0]["also_found_by"], "arXiv")
        self.assertEqual(audited["reviewed_studies"], 1)
        discovery["source"] = "pubmed"
        audited = agents.audit({"matches": [base], "literature": [discovery]})["matches"][0]
        self.assertNotIn("also_found_by", audited["references"][0])
        for change in (
            {"version": "v99"},
            {"model": "unetplusplus"},
            {"publication_id": "1505.04597"},
            {"fields": {}},
            {"id": "imagined"},
        ):
            ref["studies"] = [card | change]
            self.assertFalse(
                guardrails.output_candidate(base)["references"][0]["studies"][0]["reviewed"]
            )
        self.assertFalse(guardrails.safe_title("Contact a@b.test"))
        self.assertTrue(guardrails.public_reference("hep-th/1234567"))
        self.assertFalse(guardrails.public_reference("../1234567"))

    def test_incomplete_or_duplicate_curated_claims_abort_publication(self):
        paper = json.loads(evidence.SOURCES.read_text(encoding="utf-8"))[0]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "studies.json"

            def invalid(mutate):
                entry = copy.deepcopy(paper)
                mutate(entry)
                path.write_text(json.dumps([entry]), encoding="utf-8")
                with self.assertRaises(ValueError):
                    evidence.read_cards({}, [("smp", "unet", "segmentation", "", {})], path)

            invalid(lambda p: p.update(version="latest"))
            invalid(lambda p: p["passages"]["mask"].__setitem__(0, 0))
            invalid(lambda p: p["studies"].append(p["studies"][0]))
            invalid(lambda p: p["studies"][0]["fields"].pop("metrics"))
            invalid(lambda p: p["studies"][0]["fields"].update(metrics=["Finding", ["missing"]]))


class StudyEvidenceIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        start()
        synthetic()

    def test_advice_selects_the_study_for_the_question_in_all_four_languages(self):
        requests = (
            (
                "fr",
                "Quels modèles pourraient segmenter les polypes colorectaux sur les images de la coloscopie ?",
                "clinician",
                "population",
                "hôpital",
            ),
            (
                "en",
                "Which models could segment colorectal polyps on colonoscopy images?",
                "analyst",
                "metrics",
                "metric",
            ),
            (
                "nl",
                "Welke modellen zouden colorectale poliepen kunnen segmenteren op colonoscopie-afbeeldingen?",
                "researcher",
                "external_validation",
                "cohort",
            ),
            (
                "de",
                "Welche Modelle könnten kolorektale Polypen auf Koloskopiebildern segmentieren?",
                "general",
                "annotations",
                "Population",
            ),
        )
        with TestClient(knowledge.app) as api:
            for lang, question, audience, field, phrase in requests:
                with self.subTest(lang=lang):
                    data = api.post(
                        "/recommend",
                        json={
                            "q": question,
                            "goal": "segmentation",
                            "annotations": "masks",
                            "audience": audience,
                            "lang": lang,
                        },
                    ).json()
                    advice = data["advice"]
                    self.assertEqual(advice["status"], "candidates")
                    self.assertEqual(advice["focus_field"], field)
                    self.assertIn(phrase, advice["follow_up"])
                    self.assertEqual(
                        {m["model"] for m in advice["candidates"]}, {"unet", "unetplusplus"}
                    )
                    for row in advice["candidates"]:
                        self.assertEqual(row["study"]["id"], "colondb")
                        self.assertEqual(row["focus"], row["study"]["fields"][field])
                        self.assertIn("#page=", row["focus"]["passages"][0]["url"])
                        self.assertIn(
                            "Patient overlap and hospital-level independence are not documented",
                            row["study"]["fields"]["external_validation"]["value"],
                        )
                    self.assertNotIn(question, str(data))

    def test_advice_withholds_training_or_population_claims_and_checks_exact_variant(self):
        with TestClient(knowledge.app) as api:
            for request, status in (
                ({"goal": "count", "annotations": "points"}, "needs_annotations"),
                ({"goal": "count", "annotations": "counts"}, "needs_annotations"),
                ({"goal": "classification", "annotations": "none"}, "needs_annotations"),
                (
                    {
                        "goal": "segmentation",
                        "annotations": "masks",
                        "q": "pediatric liver MRI",
                        "model": "unet",
                    },
                    "insufficient_evidence",
                ),
                (
                    {"goal": "segmentation", "q": "retinal atrophy", "model": "unet"},
                    "insufficient_evidence",
                ),
                ({"goal": "classification", "model": "resnet18.a1_in1k"}, "insufficient_evidence"),
                ({"goal": "segmentation", "model": "resnet18"}, "insufficient_evidence"),
                ({"goal": "count", "model": "YOLO"}, "provisional"),
                (
                    {"goal": "classification", "model": "resnet18", "annotations": "image_labels"},
                    "candidates",
                ),
            ):
                with self.subTest(request=request):
                    advice = api.post("/recommend", json=request).json()["advice"]
                    self.assertEqual(advice["status"], status)
                    self.assertEqual(
                        bool(advice["candidates"]), status in {"provisional", "candidates"}
                    )
            for question in ("noyaux", "noyaux cellulaires", "cell nuclei in microscopy images"):
                with self.subTest(question=question):
                    query = {"model": "unetplusplus", "annotations": "masks", "q": question}
                    nuclei = api.post("/recommend", json=query).json()["advice"]["candidates"][0]
                    self.assertEqual(nuclei["study"]["id"], "dsb-nuclei")
                    self.assertEqual(
                        nuclei["study"]["fields"]["external_validation"]["status"], "not_documented"
                    )

    def test_related_literature_survives_when_the_requested_target_or_population_is_unsupported(
        self,
    ):
        questions = (
            "ulcers in colonoscopy images",
            "retinal cells in microscopy images",
            "retinal cell nuclei in microscopy images",
            "polyps and ulcers in colonoscopy",
            "colonoscopy images",
            "polyp segmentation in a transplant cohort",
            "polyp segmentation without colonoscopy",
            "noyaux et lésions en microscopie",
            "poliepen bij neonaten",
            "Polypen und Geschwüre bei der Koloskopie",
        )
        with TestClient(knowledge.app) as api:
            for question in questions:
                with self.subTest(question=question):
                    response = api.post(
                        "/recommend", json={"q": question, "model": "unet", "annotations": "masks"}
                    )
                    self.assertEqual(response.status_code, 200)
                    result = response.json()
                    self.assertTrue(any(model["references"] for model in result["matches"]))
                    self.assertEqual(result["advice"]["status"], "insufficient_evidence")
                    self.assertEqual(result["advice"]["candidates"], [])

    def test_local_question_never_reaches_public_agents_or_generator(self):
        with (
            TestClient(knowledge.app) as api,
            patch.dict(
                os.environ,
                {"LITERATURE_LIVE": "1", "OLLAMA_URL": "http://local", "OLLAMA_MODEL": "test"},
            ),
            patch.object(literature, "search_source", new_callable=AsyncMock) as fetch,
            patch.object(knowledge, "generator") as generator,
        ):
            fetch.side_effect = lambda provider, query: {
                "status": "ok",
                "source": provider,
                "publications": [],
            }
            generator.ainvoke = AsyncMock(return_value={"recommendations": []})
            query = {
                "model": "unet",
                "q": "internal cohort zephyr polypes",
                "public_query": "polyp segmentation",
                "annotations": "masks",
            }
            data = api.post("/recommend", json=query).json()
            self.assertEqual(data["advice"]["status"], "insufficient_evidence")
            self.assertFalse(data["advice"]["candidates"])
            self.assertNotIn("zephyr", str(fetch.await_args_list))
            self.assertNotIn("zephyr", str(generator.ainvoke.await_args))
            self.assertEqual(
                generator.ainvoke.await_args.args[0]["public_subject"], "polyp segmentation"
            )
            fetch.reset_mock()
            generator.ainvoke.reset_mock()
            api.post("/recommend", json={**query, "public_query": "private zephyr"})
            fetch.assert_not_awaited()
            self.assertEqual(generator.ainvoke.await_args.args[0]["public_subject"], "")

    def test_original_and_external_studies_keep_their_own_population_and_metrics(self):
        with TestClient(knowledge.app) as api:
            models = api.post("/recommend", json={"model": "unet", "goal": "segmentation"}).json()[
                "matches"
            ]
            cards = {
                (c["model"], c["id"]): c for model in models for c in evidence.verified_cards(model)
            }
            colon = cards["unetplusplus", "asu-mayo-polyps"]
            nuclei = cards["unetplusplus", "dsb-nuclei"]
            baseline = cards["unet", "asu-mayo-polyps"]
            self.assertEqual(
                [cell["value"] for cell in colon["fields"]["metrics"]["cells"]],
                ["32.12", "33.45"],
            )
            self.assertEqual(baseline["fields"]["metrics"]["cells"][0]["value"], "30.08")
            for card in (baseline, colon):
                self.assertIn("patient-level split", card["fields"]["population"]["value"])
                self.assertEqual(card["fields"]["external_validation"]["status"], "not_documented")
            self.assertIn("92.52", nuclei["fields"]["metrics"]["value"])
            self.assertEqual(nuclei["fields"]["external_validation"]["status"], "not_documented")
            for model, dice in (("unet", "0.512"), ("unetplusplus", "0.483")):
                card = cards[model, "colondb"]
                self.assertIn(dice, card["fields"]["metrics"]["value"])
                passage = card["fields"]["metrics"]["passages"][0]
                self.assertIn(dice, passage["quote"])
                self.assertEqual(passage["url"], "https://arxiv.org/pdf/2006.11392v4#page=7")
            variant = api.post(
                "/recommend", json={"goal": "classification", "model": "resnet18.a1_in1k"}
            ).json()["matches"][0]
            self.assertEqual(variant["reviewed_studies"], 0)
            self.assertTrue(
                all(
                    c["fields"]["population"]["status"] == "not_reviewed"
                    for ref in variant["references"]
                    for c in ref["studies"]
                )
            )
            with terminology.connect() as db:
                self.assertTrue(evidence.study_lookup(db, "segmentation", "polyp"))
                self.assertTrue(
                    agents.review_candidates(db, {"query": "polyp", "goal": "segmentation"}, [])
                )

    def test_comparison_freezes_two_locally_generated_arms_without_live_egress(self):
        with (
            TestClient(knowledge.app) as api,
            patch.object(literature, "search_source", new_callable=AsyncMock) as remote,
        ):
            data = api.post("/review-packet", json={"q": CASES[1]["query"], "goal": "segmentation"})
            self.assertEqual(data.status_code, 200)
            packet = data.json()
            self.assertTrue(packet["edition"])
            self.assertEqual(set(packet["arms"]), {"multiagent", "hybrid"})
            self.assertTrue(packet["arms"]["multiagent"])
            for arm in packet["arms"].values():
                for model in arm:
                    self.assertEqual(set(model), {"library", "model", "references"})
                    for ref in model["references"]:
                        self.assertEqual(set(ref), {"id", "title", "url", "studies"})
            remote.assert_not_awaited()
            with patch.object(graph, "paths", return_value=({}, "pending")):
                self.assertEqual(
                    api.post("/review-packet", json={"q": "medical image"}).status_code, 503
                )
            with patch.object(knowledge, "compare", side_effect=httpx.ConnectError("offline")):
                self.assertEqual(api.post("/review-packet", json={}).status_code, 503)
