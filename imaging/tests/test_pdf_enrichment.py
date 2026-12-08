import copy
import hashlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from kb_fixtures import start
from pypdf import PdfWriter

from benchmarks import pdf_extraction
from workshop_ml import (
    docling_page,
    evidence,
    literature_watch,
    pdf_enrichment,
    pdf_library,
    pdf_text,
    terminology,
)


def mixed_pdf(folder):
    pdf_extraction.prepare(folder)
    writer = PdfWriter()
    writer.append(folder / "native.pdf")
    writer.append(folder / "scan.pdf")
    writer.add_blank_page(612, 792)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def test_cell(page=1):
    return {
        "name": "Dice",
        "value": "0.72",
        "page": page,
        "table": 1,
        "row": 2,
        "column": 3,
        "row_header": [1, "Model Iris"],
        "column_header": [1, "Beta"],
    }


def image_extract(raw, page, plan):
    child = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "-i",
            "--network",
            "none",
            "--cpus",
            "2",
            "--memory",
            "5g",
            "--entrypoint",
            "python",
            os.environ["DOCLING_TEST_IMAGE"],
            "-m",
            "workshop_ml.docling_page",
            str(page),
            json.dumps(plan),
        ],
        input=raw,
        stdout=subprocess.PIPE,
        timeout=240,
        check=True,
    )
    return json.loads(child.stdout)


class TableEvidenceTests(unittest.TestCase):
    def test_numeric_value_requires_one_table_and_the_exact_model_and_column(self):
        labels = (("Group", "Model", "Dice"), ("Alpha", "Iris", "0.72"), ("", "Aspen", "0.72"))
        grid = [[SimpleNamespace(text=t, row_span=1, col_span=1) for t in line] for line in labels]
        data = SimpleNamespace(grid=grid, num_rows=3, num_cols=3)
        table = SimpleNamespace(data=data, caption_text=lambda doc: "Table 1. Dice by cohort")
        doc = SimpleNamespace(tables=[table])
        target = test_cell() | {
            "row": 3,
            "row_header": [2, "Aspen"],
            "column_header": [1, "Dice"],
            "group_header": [2, 1, "Alpha"],
        }

        def result(**change):
            return docling_page.inspect_tables(doc, [target | change])[0]

        self.assertEqual(result()["status"], "confirmed")
        self.assertEqual(result()["observed"]["group_header"], "Alpha")
        for modified in (
            {"row": 2},
            {"column": 2},
            {"value": "0.720"},
            {"row": 9},
            {"row_header": [2, "Iris"]},
            {"column_header": [1, "IoU"]},
            {"group_header": [2, 1, "Beta"]},
            {"table": 2},
        ):
            self.assertEqual(result(**modified)["status"], "needs_review")
        grid[2][1].row_span = 2
        self.assertEqual(result()["status"], "needs_review")
        grid[2][1].row_span = 1
        grid[2][2].col_span = 2
        self.assertEqual(result()["status"], "needs_review")
        grid[2][2].col_span = 1
        grid[2][0].text = "Beta"
        self.assertEqual(result()["status"], "needs_review")
        grid[2][0].text = ""
        doc.tables.append(table)
        self.assertEqual(result()["status"], "needs_review")
        doc.tables.pop()
        data.num_rows = 99999
        self.assertEqual(result()["status"], "needs_review")

    def test_card_coordinates_are_versioned_and_machine_checks_cannot_rewrite_them(self):
        cards = evidence.approved_cards()
        cells = [cell for card in cards.values() for cell in card["fields"]["metrics"]["cells"]]
        self.assertEqual(len(cells), 11)
        card = cards["smp", "unetplusplus", "1807.10165", "asu-mayo-polyps"]
        cell = card["fields"]["metrics"]["cells"][0]
        self.assertEqual(
            (cell["page"], cell["table"], cell["row"], cell["column"], cell["value"]),
            (7, 3, 6, 4, "32.12"),
        )
        self.assertEqual(evidence.table_pages("1807.10165", "v2", card["pdf_sha256"]), {})
        self.assertEqual(evidence.table_pages("1807.10165", "v1", "0" * 64), {})
        archived = copy.deepcopy(card)
        archived.pop("pdf_sha256")
        archived["fields"]["metrics"].pop("cells")
        model = {"library": "smp", "model": "unetplusplus"}
        ref = {"id": "1807.10165", "studies": [archived]}
        self.assertEqual(evidence.bound_studies(model, ref), [card])
        identifier = evidence.cell_id(card["pdf_sha256"], cell)
        unreviewed = evidence.unreviewed("smp", "unetplusplus", "other", "Other")
        for definition, status in (
            (cell, "confirmed"),
            (cell, "needs_review"),
            (cell | {"value": "92.52"}, None),
        ):
            data = {
                "matches": [model | {"references": [{"studies": [card, unreviewed]}]}],
                "advice": {"focus_field": "metrics", "candidates": [{"study": card}]},
            }
            evidence.display_checks(data, {identifier: (definition, status, "docling-test")})
            field = data["advice"]["candidates"][0]["focus"]["cells"][0]
            self.assertEqual(field.get("extraction_status"), status)
            self.assertEqual(
                data["matches"][0]["references"][0]["studies"][0]["fields"]["metrics"]["cells"][0],
                field,
            )
            self.assertNotIn("extraction_status", cell)

    def test_routing_uses_physical_pages_and_skips_blank_pages(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            raw = mixed_pdf(path)
            native = pdf_text.inspect_pdf(raw)
            self.assertEqual((native["page_count"], native["scans"]), (3, [2]))
            self.assertEqual({p for p, _, _ in native["passages"]}, {1})
            with self.assertRaisesRegex(ValueError, "does not match"):
                pdf_enrichment.verify_file(path / "scan.pdf")
            with (
                patch.object(pdf_enrichment, "MAX_PDF", 10),
                self.assertRaisesRegex(ValueError, "budget"),
            ):
                pdf_enrichment.verify_file(path / "scan.pdf")


@unittest.skipUnless(os.getenv("LITERATURE_OBJECT_ENDPOINT"), "requires the research PDF library")
class EnrichmentIntegrationTests(unittest.TestCase):
    def test_native_then_ocr_retry_reindex_and_metric_provenance(self):
        collection = start()
        temp = self.enterContext(tempfile.TemporaryDirectory())
        raw = mixed_pdf(Path(temp))
        pid = "pmid:999999992"
        bucket = "test-enrichment-" + uuid4().hex
        self.enterContext(patch.dict(os.environ, {"LITERATURE_OBJECT_BUCKET": bucket}))
        digest = pdf_library.store_pdf(raw)
        self.assertEqual(digest, hashlib.sha256(raw).hexdigest())

        def cleanup():
            store = pdf_library.storage()
            store.delete_object(Bucket=bucket, Key=f"pdf/{digest}.pdf")
            store.delete_bucket(Bucket=bucket)
            with terminology.connect() as db:
                db.execute("DELETE FROM kb.literature_watch WHERE pid=%s", (pid,))
                db.execute("DELETE FROM kb.metric_extraction WHERE sha256=%s", (digest,))

        self.addCleanup(cleanup)
        scanned = test_cell(page=2)
        plans = {1: [test_cell()], 2: [scanned]}
        self.enterContext(patch.object(evidence, "table_pages", return_value=plans))

        def extract(article, num, plan):
            self.assertEqual(article, raw)
            self.assertEqual(plan["ocr"], num == 2)
            if os.getenv("DOCLING_TEST_IMAGE"):
                return image_extract(article, num, plan)
            text = "Segmentation study, Model Iris 0.72" if num == 2 else ""
            return {
                "text": text,
                "metrics": [
                    {
                        "table": 1,
                        "row": 2,
                        "column": 3,
                        "status": "confirmed",
                        "observed": {"value": "0.72"},
                    }
                ],
                "extractor": "docling-test",
            }

        with terminology.connect() as db:
            db.execute(
                """INSERT INTO kb.literature_watch(pid,title,revision,status,sha256,collection,license,pdf_url)
                       VALUES (%s,'Segmentation','2026','no_text',%s,%s,'cc0','https://arxiv.org/pdf/test')""",
                (pid, digest, collection),
            )
            self.assertTrue(literature_watch.index_one(db))
            self.assertEqual(
                db.execute(
                    "SELECT page FROM kb.pdf_enrichment WHERE pid=%s ORDER BY page", (pid,)
                ).fetchall(),
                [(1,), (2,)],
            )
            with patch.object(pdf_enrichment, "extract", side_effect=TimeoutError):
                self.assertTrue(pdf_enrichment.process_one(db))
            self.assertEqual(
                db.execute("SELECT extractor FROM kb.pdf_passage WHERE pid=%s", (pid,)).fetchall(),
                [("pdfium",)],
            )
            self.assertEqual(
                db.execute(
                    "SELECT last_error FROM kb.pdf_enrichment WHERE pid=%s AND page=1", (pid,)
                ).fetchone(),
                ("TimeoutError",),
            )
            db.execute("UPDATE kb.pdf_enrichment SET next_attempt=now() WHERE pid=%s", (pid,))
            with patch.object(pdf_enrichment, "extract", side_effect=extract) as engine:
                for _ in range(2):
                    self.assertTrue(pdf_enrichment.process_one(db))
                self.assertFalse(pdf_enrichment.process_one(db))
                self.assertEqual(engine.call_count, 2)
                pdf_library.index(db, pid, digest, collection)
                self.assertFalse(pdf_enrichment.process_one(db))
            self.assertEqual(
                db.execute(
                    "SELECT page,extractor FROM kb.pdf_passage WHERE pid=%s ORDER BY page", (pid,)
                ).fetchall(),
                [(1, "pdfium"), (2, "docling-ocr")],
            )
            self.assertEqual(
                db.execute(
                    "SELECT page,table_number,row_number,column_number,status FROM kb.metric_extraction WHERE sha256=%s ORDER BY page",
                    (digest,),
                ).fetchall(),
                [(1, 1, 2, 3, "confirmed"), (2, 1, 2, 3, "confirmed")],
            )
            self.assertTrue(
                any(
                    hit["page"] == 2 and hit["extractor"] == "docling-ocr"
                    for hit in pdf_library.search(db, "Segmentation study")
                )
            )
            with self.assertRaises(ValueError):
                pdf_enrichment.save_checks(
                    db, digest, 2, [scanned], {"metrics": [{"table": 2, "row": 2, "column": 3}]}
                )


@unittest.skipUnless(os.getenv("DOCLING_TEST_IMAGE"), "requires the document indexing image")
class OfflineDoclingTests(unittest.TestCase):
    def test_real_worker_reads_only_the_requested_sheet_and_rejects_a_swapped_label(self):
        with tempfile.TemporaryDirectory() as temp:
            raw = mixed_pdf(Path(temp))
        expected = test_cell(page=2)
        wrong = expected | {"row_header": [1, "Model Aspen"]}
        result = image_extract(raw, 2, {"ocr": True, "cells": [expected, wrong]})
        self.assertIn("0.72", result["text"])
        self.assertEqual([r["status"] for r in result["metrics"]], ["confirmed", "needs_review"])
