import asyncio
import json
import os
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from starlette.testclient import TestClient

from workshop_ml import knowledge, ollama, pdf_library, pdf_synthesis, vectors
from workshop_ml.article_sources import PMC


def hit(version="v2", **fields):
    return {
        "sha256": "a" * 64,
        "version": version,
        "page": 7,
        "title": "Segmentation study",
        "passage": "A first control sentence. " * 22 + "The external cohort included 85 images.",
        **fields,
    }


class ColdRequestTests(unittest.TestCase):
    def test_first_post_waits_for_preload_and_verification_after_the_retrieval_deadline(self):
        retrieved = asyncio.Event()
        finding = "Shifted windows allow connections between local windows."
        paper = hit(page=1, title="Swin Transformer", passage=finding)
        reference = hit(page=13, in_references=True, passage="Liu et al. Swin Transformer.")
        claim = "Les fenêtres décalées permettent des connexions entre fenêtres locales."

        async def preload(*args):
            await retrieved.wait()
            await asyncio.sleep(0.03)
            return True

        async def catalogue(context):
            self.assertEqual(context["runner_status"], "warming")
            retrieved.set()
            return [], {
                "article_passages": [paper, reference],
                "graph_status": "ready",
                "vector_status": "ready",
            }

        with (
            patch.dict(os.environ, {"OLLAMA_URL": "http://local", "OLLAMA_PRELOAD": "1"}),
            patch.object(knowledge, "RAG_RESPONSE_BUDGET", 0.02),
            patch.object(knowledge.agents, "discovery_providers", return_value=[]),
            patch.object(knowledge.catalogue_agent, "ainvoke", side_effect=catalogue),
            patch.object(ollama, "preload", side_effect=preload) as warm,
            patch.object(
                ollama,
                "generate",
                side_effect=[
                    (
                        {
                            "statements": [
                                {"text": claim, "sources": [{"id": 0, "support": finding}]}
                            ]
                        },
                        0,
                    ),
                    ({"language": "fr", "verdict": "entailed"}, 0),
                ],
            ) as model,
            TestClient(knowledge.app) as api,
        ):
            result = api.post(
                "/recommend",
                json={
                    "q": "Pourquoi Swin Transformer utilise-t-il des fenêtres décalées ?",
                    "lang": "fr",
                },
            )
        self.assertEqual(result.status_code, 200)
        summary = result.json()["pdf_synthesis"]
        self.assertEqual(summary["status"], "generated")
        (statement,) = summary["statements"]
        (citation,) = statement["citations"]
        self.assertEqual(statement["text"], claim)
        self.assertEqual(
            (citation["quote"], citation["page"], citation["version"]), (finding, 1, "v2")
        )
        warm.assert_awaited_once()
        self.assertEqual(model.await_count, 2)


class SummaryTests(unittest.IsolatedAsyncioTestCase):
    def context(self, **fields):
        return {
            "lang": "fr",
            "query": "private zephyr cohort",
            "public_query": "external validation",
            "rag_deadline": asyncio.get_running_loop().time() + 2,
            "article_passages": [hit()],
            **fields,
        }

    async def test_source_after_420_characters_and_version_are_bound_on_the_server(self):
        answer = {
            "statements": [
                {
                    "text": "La cohorte externe comprenait 85 images.",
                    "sources": [{"id": 0, "support": "  The external cohort included 85 images. "}],
                }
            ]
        }
        with (
            patch.dict(os.environ, {"OLLAMA_URL": "http://local", "OLLAMA_MODEL": "tiny"}),
            patch.object(
                ollama,
                "generate",
                side_effect=[(answer, 0), ({"language": "fr", "verdict": "entailed"}, 0)],
            ) as model,
        ):
            result = await pdf_synthesis.summarize(self.context())
        payload = model.await_args_list[0].args[0]
        self.assertNotIn("zephyr", str(payload))
        prompt = json.loads(payload["prompt"])
        self.assertEqual((prompt["language"], prompt["topic"]), ("fr", "external validation"))
        schema = payload["format"]["properties"]["statements"]
        self.assertLessEqual(schema["maxItems"], 2)
        self.assertEqual(schema["items"]["properties"]["sources"]["maxItems"], 1)
        allowed = schema["items"]["properties"]["sources"]["items"]["oneOf"]
        for variant, excerpt in zip(allowed, prompt["excerpts"], strict=True):
            self.assertEqual(variant["properties"]["id"]["const"], excerpt["id"])
            self.assertEqual(variant["properties"]["support"]["enum"], excerpt["supports"])
            self.assertTrue(all(s in excerpt["text"] for s in excerpt["supports"]))
        (statement,) = result["statements"]
        (citation,) = statement["citations"]
        self.assertEqual(result["status"], "generated")
        self.assertEqual(
            citation,
            {
                "title": "Segmentation study",
                "page": 7,
                "version": "v2",
                "sha256": "a" * 64,
                "quote": "The external cohort included 85 images.",
            },
        )

    async def test_only_evidence_offered_in_this_generation_can_reach_review(self):
        duplicated = "A baseline scan was collected."
        first = "The authors inspected each image."
        second = "The scans underwent independent review."
        hidden = "The readers recorded their decisions."
        context = self.context(
            article_passages=[
                hit(page=page, passage=quote)
                for page, quote in enumerate([duplicated, first, second, duplicated, hidden], 1)
            ]
        )
        claim = "Les auteurs ont inspecté chaque image."
        source = {"id": 1, "support": first}
        valid = {"text": claim, "sources": [source]}
        other = {
            "text": "Les examens ont été revus indépendamment.",
            "sources": [{"id": 2, "support": second}],
        }
        for case, rows in (
            ("unoffered source", [valid, {**other, "sources": [{"id": 4, "support": hidden}]}]),
            (
                "unoffered substring",
                [{**valid, "sources": [{"id": 1, "support": "inspected each image"}]}],
            ),
            ("repeated source", [{**valid, "sources": [source, source]}]),
            ("three findings", [valid, other, valid]),
        ):
            with (
                self.subTest(case=case),
                patch.object(ollama, "configuration", return_value=("http://local", "model")),
                patch.object(ollama, "generate", return_value=({"statements": rows}, 0)) as model,
            ):
                result = await pdf_synthesis.summarize(context)
                model.assert_awaited_once()
                menu = json.loads(model.await_args.args[0]["prompt"])["excerpts"]
                self.assertEqual(
                    [(o["id"], o["supports"]) for o in menu], [(1, [first]), (2, [second])]
                )
                self.assertEqual(result["status"], "extractive")
                self.assertEqual(
                    [row["text"] for row in result["statements"]], [duplicated, first, second]
                )
                for row in result["statements"]:
                    self.assertEqual(row["text"], row["citations"][0]["quote"])

        with (
            patch.object(ollama, "configuration", return_value=("http://local", "model")),
            patch.object(
                ollama,
                "generate",
                side_effect=[
                    ({"statements": [valid, other]}, 0),
                    ({"language": "fr", "verdict": "entailed"}, 0),
                    ({"language": "fr", "verdict": "entailed"}, 0),
                ],
            ) as model,
        ):
            result = await pdf_synthesis.summarize(context)
        self.assertEqual(result["status"], "generated")
        self.assertEqual(model.await_count, 3)
        self.assertEqual([row["citations"][0]["page"] for row in result["statements"]], [2, 3])

    async def test_one_offer_limits_the_draft_to_one_finding(self):
        quote = "The authors inspected each image."
        row = {
            "text": "Les auteurs ont inspecté chaque image.",
            "sources": [{"id": 0, "support": quote}],
        }
        with (
            patch.object(ollama, "configuration", return_value=("http://local", "model")),
            patch.object(ollama, "generate", return_value=({"statements": [row, row]}, 0)) as model,
        ):
            result = await pdf_synthesis.summarize(
                self.context(article_passages=[hit(passage=quote)])
            )
        model.assert_awaited_once()
        self.assertEqual(result["status"], "extractive")
        self.assertEqual(result["statements"][0]["text"], quote)

    async def test_unrelated_evidence_or_wrong_output_language_recovers_exact_excerpts(self):
        context = self.context()
        refs = pdf_synthesis.excerpts(context["article_passages"], context["query"])
        claim = {
            "statements": [
                {
                    "text": "The authors reported the cohort size.",
                    "sources": [{"id": 0, "support": refs[0]["quote"]}],
                }
            ]
        }
        for checked in (
            {"language": "en", "verdict": "entailed"},
            {"language": "fr", "verdict": "insufficient"},
            {"language": "fr", "verdict": "contradicted"},
        ):
            with (
                self.subTest(checked=checked),
                patch.object(ollama, "configuration", return_value=("http://local", "model")),
                patch.object(ollama, "generate", side_effect=[(claim, 0), (checked, 0)]) as model,
            ):
                result = await pdf_synthesis.summarize(context)
                self.assertEqual(result["status"], "extractive")
                verify = json.loads(model.await_args.args[0]["prompt"])
                self.assertEqual(verify["evidence"], refs[0]["quote"])
                self.assertNotIn("zephyr", str(verify))

    async def test_swin_description_cannot_be_published_as_a_gain_even_if_judge_would_accept(self):
        quote = "We propose a hierarchical Transformer whose representation is computed with shifted windows."
        source = {"quote": quote}
        claim = "Un Transformer à fenêtres décalées améliore la représentation visuelle."
        with patch.object(
            ollama, "generate", return_value=({"language": "fr", "verdict": "entailed"}, 0)
        ) as judge:
            for citations in ([source], [source, {"quote": "Video swin transformer, 2021."}]):
                row = {"text": claim, "citations": citations}
                result = await pdf_synthesis.review(
                    {"statements": [row]}, {"citations": [source], "language": "fr"}
                )
                self.assertEqual(result["status"], "extractive")
                self.assertEqual(result["statements"][0]["text"], quote)
            judge.assert_not_awaited()

    async def test_judge_sees_only_one_pair_and_cannot_transfer_evidence(self):
        sources = [
            {"quote": "The windows connect across layers."},
            {"quote": "The model was tested on images."},
        ]
        rows = [
            {"text": "Les fenêtres communiquent entre les couches.", "citations": sources[:1]},
            {"text": "Les fenêtres communiquent sur des images.", "citations": sources[1:]},
        ]
        with patch.object(
            ollama,
            "generate",
            side_effect=[
                ({"language": "fr", "verdict": "entailed"}, 0),
                ({"language": "fr", "verdict": "insufficient"}, 0),
            ],
        ) as judge:
            result = await pdf_synthesis.review(
                {"statements": rows}, {"citations": sources, "language": "fr"}
            )
        self.assertEqual(result, {"status": "generated", "statements": rows[:1]})
        prompts = [json.loads(call.args[0]["prompt"]) for call in judge.await_args_list]
        self.assertEqual(
            prompts,
            [
                {"claim": row["text"], "evidence": source["quote"]}
                for row, source in zip(rows, sources, strict=True)
            ],
        )

        with patch.object(
            ollama,
            "generate",
            side_effect=[({"language": "fr", "verdict": "entailed"}, 0), TimeoutError],
        ):
            partial = await pdf_synthesis.review(
                {"statements": rows}, {"citations": sources, "language": "fr"}
            )
        self.assertEqual(partial, result)

    async def test_negated_or_tentative_gain_cannot_become_a_positive_finding(self):
        for quote in (
            "The new method did not improve accuracy.",
            "The method may improve accuracy.",
        ):
            row = {"text": "La méthode améliore la précision.", "citations": [{"quote": quote}]}
            with patch.object(ollama, "generate") as judge:
                self.assertFalse(await pdf_synthesis.entailed(row, "fr"))
                judge.assert_not_awaited()

    async def test_synthesis_cannot_claim_authorship_or_refer_to_missing_context(self):
        source = {"quote": "To address these differences, we propose a hierarchical Transformer."}
        for claim in (
            "Nous proposons un Transformer hiérarchique.",
            "Les auteurs proposent un Transformer pour traiter ces différences.",
            "We propose a hierarchical Transformer.",
        ):
            with patch.object(ollama, "generate") as judge:
                self.assertFalse(
                    await pdf_synthesis.entailed({"text": claim, "citations": [source]}, "fr")
                )
                judge.assert_not_awaited()

    async def test_reference_only_page_has_no_evidence_in_any_generation_mode(self):
        for settings in ({}, {"runner_status": "warming"}, {"cag_status": "unavailable"}):
            context = self.context(
                article_passages=[
                    hit(passage="Shifted windows improve performance.", in_references=True)
                ],
                **settings,
            )
            with patch.object(ollama, "generate") as model:
                self.assertEqual(
                    await pdf_synthesis.summarize(context),
                    {"status": "no_evidence", "statements": []},
                )
                model.assert_not_awaited()

    def test_preceding_sections_and_pdfium_discretionary_break(self):
        self.assertTrue(
            pdf_library.starts_in_references(
                ["We provide references to other trials.", "References [1] A. Smith."]
            )
        )
        self.assertFalse(
            pdf_library.starts_in_references(
                ["Appendix A. Additional results.", "References [1] A. Smith."]
            )
        )
        self.assertFalse(pdf_library.starts_in_references([]))
        self.assertEqual(
            pdf_library.reading_text("lim\x02iting; 1\x022, X\x01Z"), "limiting; 1\x022, X\x01Z"
        )

    async def test_truncated_french_statement_and_its_continuation_do_not_reach_the_reader(self):
        source = {"quote": "The number of published methods makes choosing a baseline difficult."}
        summary = {
            "statements": [
                {
                    "text": "Il est devenu difficile de choisir une architecture lors de la mise au",
                    "citations": [source],
                },
                {
                    "text": "problème, particulièrement pour un nouveau problème clinique.",
                    "citations": [source],
                },
            ]
        }
        with patch.object(ollama, "generate") as judge:
            result = await pdf_synthesis.review(summary, {"citations": [source], "language": "fr"})
        self.assertEqual(result["status"], "extractive")
        self.assertEqual(result["statements"][0]["text"], source["quote"])
        judge.assert_not_awaited()

    async def test_fabricated_sources_numbers_and_server_errors_recover_original_excerpts(self):
        source = {"id": 0, "support": "The external cohort included 85 images."}
        for reply in (
            {"text": "Unsupported result", "sources": [-1]},
            {"text": "Unsupported result", "sources": [source | {"id": True}]},
            {"text": "Unsupported result", "sources": [source | {"support": "85"}]},
            {
                "text": "Unsupported result",
                "sources": [source | {"support": "The external cohort included 2 masks."}],
            },
            {"text": "The external cohort included 1500000 images.", "sources": [source]},
            {"text": "https://forged.example", "sources": [source]},
            {
                "text": "On page 85 the paper cites [a link](/articles/forged.pdf).",
                "sources": [source],
            },
            {"text": "The v85 revision found similar results.", "sources": [source]},
            {"text": "Unsupported result", "sources": []},
        ):
            with (
                self.subTest(reply=reply),
                patch.object(ollama, "configuration", return_value=("http://local", "model")),
                patch.object(ollama, "generate", return_value=({"statements": [reply]}, 0)),
            ):
                result = await pdf_synthesis.summarize(self.context())
                self.assertEqual(result["status"], "extractive")
                for row in result["statements"]:
                    self.assertEqual(row["text"], row["citations"][0]["quote"])
        with (
            patch.object(ollama, "configuration", return_value=("http://local", "model")),
            patch.object(ollama, "generate", side_effect=TimeoutError),
        ):
            self.assertEqual(
                (await pdf_synthesis.summarize(self.context()))["status"], "extractive"
            )

    def test_support_cannot_be_attributed_to_another_page_or_an_ambiguous_excerpt(self):
        p3 = "The challenge comprised different target regions, modalities and challenging characteristics."
        p7 = "We organized the first biomedical image segmentation challenge."
        citations = [{"page": 3, "quote": p3}, {"page": 7, "quote": p7}]
        support = "different target regions, modalities and challenging characteristics"
        row = {
            "text": "Le défi comportait plusieurs régions cibles et modalités.",
            "sources": [{"id": 1, "support": support}],
        }
        with self.assertRaises(ValueError):
            pdf_synthesis.resolve({"statements": [row]}, citations)
        row["sources"][0]["id"] = 0
        summary = pdf_synthesis.resolve({"statements": [row]}, citations)
        self.assertEqual(summary["statements"][0]["citations"], citations[:1])
        with self.assertRaises(ValueError):
            pdf_synthesis.resolve({"statements": [row]}, citations + [{"page": 2, "quote": p3}])

    def test_truncated_last_sentence_of_a_full_width_hit_is_not_used_as_evidence(self):
        body = "A complete result. " * 60 + "The challenge had many important exceptions"
        body += " remaining" * 100
        selected = pdf_synthesis.excerpts([hit(passage=body[:1200])], "challenge")
        self.assertEqual([c["quote"] for c in selected], ["A complete result."])
        byline = "ARTICLE Clinical MRI Jane Doe 1,42, Kim Roe 2,42, Jo Poe 3,42. The challenge included six tasks."
        self.assertEqual(
            [c["quote"] for c in pdf_synthesis.excerpts([hit(passage=byline)], "MRI")],
            ["The challenge included six tasks."],
        )

    async def test_cold_portal_job_survives_poll_and_is_shared_with_sync_request(self):
        release = asyncio.Event()
        claim = "La cohorte externe comprenait 85 images."
        rows = [
            {
                "text": claim,
                "sources": [{"id": 0, "support": "The external cohort included 85 images."}],
            },
            {
                "text": "Une phrase témoin.",
                "sources": [{"id": 1, "support": "A first control sentence."}],
            },
        ]

        async def preload(*args):
            await release.wait()
            return True

        async def verify(row, language):
            if row["text"] == claim:
                return True
            await asyncio.Event().wait()

        with (
            patch.object(ollama, "configuration", return_value=("http://local", "model")),
            patch.object(ollama, "preload", side_effect=preload),
            patch.object(ollama, "generate", return_value=({"statements": rows}, 0)) as model,
            patch.object(pdf_synthesis, "entailed", side_effect=verify) as judge,
            patch.object(pdf_synthesis, "GENERATION_TIMEOUT", 0.1),
        ):
            resident = ollama.ResidentModel("http://local", "model")
            self.addAsyncCleanup(resident.close)
            cold = self.context(runner_status="warming", rag_deadline=0)
            for _ in range(2):
                result = await pdf_synthesis.summarize(cold, resident, respond_async=True)
                self.assertEqual(result["status"], "warming")
            self.assertEqual(len(resident.rankings), 1)
            model.assert_not_awaited()
            release.set()
            result = await pdf_synthesis.summarize(cold, resident)
            self.assertEqual(result["status"], "generated")
            self.assertEqual([row["text"] for row in result["statements"]], [claim])
            model.assert_awaited_once()
            self.assertEqual(judge.await_count, 2)

    async def test_pdf_only_polls_follow_preload_retries_and_stop_on_terminal_failure(self):
        question = knowledge.validate_descriptors(
            {"q": "Que contient la cohorte externe ?", "lang": "fr"}
        )
        finding = "The external cohort included 85 images."
        diagnostics = {
            "article_passages": [hit(passage=finding)],
            "graph_status": "ready",
            "vector_status": "ready",
        }
        statement = {
            "text": "La cohorte externe comprenait 85 images.",
            "sources": [{"id": 0, "support": finding}],
        }
        for attempts, statuses in (
            ([None, True], ["warming", "generated"]),
            ([None, None, None], ["warming", "warming", "extractive"]),
        ):
            with (
                self.subTest(attempts=attempts),
                patch.object(ollama, "configuration", return_value=("http://local", "model")),
                patch.object(ollama, "preload", side_effect=attempts) as preload,
                patch.object(knowledge.agents, "discovery_providers", return_value=[]),
                patch.object(knowledge.catalogue_agent, "ainvoke", return_value=([], diagnostics)),
                patch.object(ollama, "generate", return_value=({"statements": [statement]}, 0)),
                patch.object(pdf_synthesis, "entailed", return_value=True),
            ):
                resident = ollama.ResidentModel("http://local", "model")
                self.addAsyncCleanup(resident.close)
                await resident.task
                for expected in statuses:
                    result = await knowledge.orchestrate(question, resident, respond_async=True)
                    self.assertEqual(result["generation_status"], "not_requested")
                    self.assertEqual(result["pdf_synthesis"]["status"], expected)
                    resident.next_check = 0  # Elapse the backoff before the next portal poll.
                self.assertEqual(preload.await_count, len(attempts))

    async def test_stalled_preload_is_bounded_and_can_later_recover(self):
        release = asyncio.Event()

        async def preload(*args):
            await release.wait()
            return True

        with (
            patch.object(ollama, "configuration", return_value=("http://local", "model")),
            patch.object(ollama, "preload", side_effect=preload),
            patch.object(ollama, "generate", return_value=({"statements": []}, 0)) as model,
            patch.object(pdf_synthesis, "GENERATION_TIMEOUT", 0.03),
        ):
            resident = ollama.ResidentModel("http://local", "model")
            self.addAsyncCleanup(resident.close)
            cold = self.context(runner_status="warming")
            first = await asyncio.wait_for(pdf_synthesis.summarize(cold, resident), 1)
            self.assertEqual(first["status"], "extractive")
            pending = await asyncio.wait_for(
                pdf_synthesis.summarize(cold, resident, respond_async=True), 1
            )
            self.assertEqual(pending["status"], "warming")
            self.assertFalse(resident.task.done())
            model.assert_not_awaited()
            release.set()
            await resident.task
            await pdf_synthesis.summarize(self.context(), resident)
            model.assert_awaited_once()

    async def test_deferred_invalid_or_timed_out_generation_completes_for_subsequent_polls(self):
        for timed_out in (False, True):
            finished = asyncio.Event()

            async def fail_model(*args, **kwargs):
                await finished.wait()
                return {"statements": [{"text": "Invalid reference", "sources": [-1]}]}, 0

            with (
                self.subTest(timed_out=timed_out),
                patch.object(ollama, "configuration", return_value=("http://local", "model")),
                patch.object(ollama, "preload", return_value=True),
                patch.object(ollama, "generate", side_effect=fail_model) as model,
                patch.object(pdf_synthesis, "GENERATION_TIMEOUT", 0.03),
            ):
                resident = ollama.ResidentModel("http://local", "model")
                self.addAsyncCleanup(resident.close)
                cold = await pdf_synthesis.summarize(
                    self.context(rag_deadline=0), resident, respond_async=True
                )
                self.assertEqual(cold["status"], "warming")
                if not timed_out:
                    finished.set()
                for _ in range(2):
                    result = await pdf_synthesis.summarize(self.context(), resident)
                    self.assertEqual(result["status"], "extractive")
                    self.assertTrue(result["statements"])
                model.assert_awaited_once()

    async def test_empty_disabled_expired_cold_and_deferred_paths(self):
        with patch.object(ollama, "configuration", return_value=("", "")):
            self.assertEqual(
                (await pdf_synthesis.summarize(self.context()))["status"], "extractive"
            )
            empty = await pdf_synthesis.summarize(self.context(article_passages=[hit(sha256=None)]))
            self.assertEqual(empty, {"status": "no_evidence", "statements": []})
        with patch.object(ollama, "configuration", return_value=("http://local", "model")):
            cold = await pdf_synthesis.summarize(self.context(runner_status="warming"))
            self.assertEqual(cold["status"], "warming")
            self.assertTrue(cold["statements"])
            resident = MagicMock()
            resident.rank = AsyncMock(return_value=(False, None))
            result = await pdf_synthesis.summarize(self.context(), resident, respond_async=True)
            self.assertEqual(result["status"], "warming")
            evidence = resident.rank.await_args.args[0]
            old = evidence["citations"][0]
            await pdf_synthesis.summarize(
                self.context(article_passages=[hit("v3", sha256="b" * 64)]), resident
            )
            newest = resident.rank.await_args.args[0]["citations"][0]
            self.assertNotEqual(
                (old["sha256"], old["version"]), (newest["sha256"], newest["version"])
            )
            self.assertNotIn("zephyr", str(evidence))
            with patch.object(ollama, "generate", return_value=({"statements": []}, 0)):
                rejected = await pdf_synthesis.generate(evidence)
                self.assertEqual(rejected["status"], "extractive")
                self.assertTrue(rejected["statements"])

            async def block(*args, **kwargs):
                await asyncio.Event().wait()

            with patch.object(ollama, "generate", side_effect=block):
                timed = await pdf_synthesis.summarize(
                    self.context(rag_deadline=0), respond_async=True
                )
                self.assertEqual(timed["status"], "extractive")

    def test_exact_publisher_version_and_digest_fallback(self):
        src = f"{PMC}/metadata/PMC9287542.1.json"
        pdf = f"{PMC}/PMC9287542.1/PMC9287542.1.pdf"
        pubmed = "pmid:35840566"
        doi = "https://doi.org/10.1234/abc"
        arxiv = "1807.10165"
        exact = f"https://arxiv.org/abs/{arxiv}v2"
        for pid, revision, metadata, url, expected in (
            (pubmed, "2022-07-14", src, pdf, "PMC9287542.1"),
            (pubmed, "2022-07-14", src, pdf + ".old", "sha256:abc"),
            (pubmed, "2022-07-14", None, None, "sha256:abc"),
            (doi, "v2", exact, None, "sha256:abc"),
            (doi, "", src, pdf, "PMC9287542.1"),
            (arxiv, "v2", exact, None, "v2"),
            (arxiv, "v2", None, None, "sha256:abc"),
            (arxiv, "2022", exact, None, "sha256:abc"),
        ):
            with self.subTest(pid=pid, revision=revision, metadata=metadata):
                self.assertEqual(
                    pdf_library.version_label(pid, revision, metadata, url, "abc"), expected
                )

    def test_dense_retrieval_over_stale_versions_keeps_valid_pagination(self):
        db = MagicMock()
        db.execute.side_effect = [[], [("new",)]]
        with (
            patch.object(pdf_library.retrieval, "projection"),
            patch.object(vectors, "client"),
            patch.object(vectors, "nearest", side_effect=[["old"] * 20, ["new"]]) as search,
        ):
            self.assertEqual(pdf_library.dense_passages(db, "corpus", "polyp"), ["new"])
        self.assertEqual([call.kwargs["offset"] for call in search.call_args_list], [0, 20])
