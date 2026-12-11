"""Comparisons must describe a shared published measurement for two different models."""

import copy
import unittest
from unittest.mock import patch

from workshop_ml import evidence


def candidate(card):
    return {
        "library": card["library"],
        "model": card["model"],
        "references": [{"id": card["publication_id"], "studies": [card]}],
    }


class MetricComparisonTests(unittest.TestCase):
    def test_published_coordinates_keep_variants_precision_and_extraction_status(self):
        cards = [
            c for c in evidence.approved_cards().values() if c["model"] in {"unet", "unetplusplus"}
        ]
        matches = [candidate(card) for card in reversed(cards)]
        asu = next(c for c in cards if c["id"] == "asu-mayo-polyps" and c["model"] == "unet")
        cell = asu["fields"]["metrics"]["cells"][0]
        observation = {evidence.cell_id(asu["pdf_sha256"], cell): (cell, "needs_review", "Docling")}
        comparisons = evidence.comparable_metrics(matches + matches, observation)
        self.assertEqual(len(comparisons), 3)
        asu_iou, colon_dice, colon_iou = comparisons
        self.assertEqual(asu_iou["url"], "https://arxiv.org/pdf/1807.10165v1#page=7")
        self.assertEqual((asu_iou["metric"], asu_iou["column_label"]), ("IoU (%)", "colon polyp"))
        self.assertEqual(
            [(r["variant"], r["value"]) for r in asu_iou["rows"]],
            [("U-Net [9]", "30.08"), ("UNet++ w/o DS", "33.45"), ("UNet++ w/ DS", "32.12")],
        )
        self.assertEqual(asu_iou["rows"][0]["extraction_status"], "needs_review")
        for group, name, values in (
            (colon_dice, "mean Dice", ["0.512", "0.483"]),
            (colon_iou, "mean IoU", ["0.444", "0.410"]),
        ):
            self.assertEqual(group["url"], "https://arxiv.org/pdf/2006.11392v4#page=7")
            self.assertEqual(
                (group["metric"], group["column_label"], group["group_label"]),
                (name, name, "ColonDB"),
            )
            self.assertEqual([r["value"] for r in group["rows"]], values)

    def test_only_exact_card_bindings_supply_comparable_values_including_legacy_records(self):
        first, second = [
            copy.deepcopy(c)
            for c in evidence.approved_cards().values()
            if c["id"] == "asu-mayo-polyps"
        ]
        single = candidate(second)
        self.assertEqual(evidence.comparable_metrics([single, single], {}), [])
        first.pop("pdf_sha256")
        first["fields"]["metrics"].pop("cells")
        self.assertEqual(len(evidence.comparable_metrics([candidate(first), single], {})), 1)
        first["fields"]["metrics"]["value"] = "Unverified value"
        self.assertEqual(evidence.comparable_metrics([candidate(first), single], {}), [])
        self.assertEqual(evidence.comparable_metrics([], {}), [])

    def test_separate_provenance_metrics_and_headers_do_not_form_a_comparison(self):
        first, second = [
            c for c in evidence.approved_cards().values() if c["id"] == "asu-mayo-polyps"
        ]
        for field, value in (
            ("publication_id", "0000.00000"),
            ("version", "v2"),
            ("pdf_sha256", "0" * 64),
            ("id", "other-cohort"),
            ("page", 9),
            ("table", 4),
            ("column", 99),
            ("name", "Dice (%)"),
            ("column_header", [2, "cell nuclei"]),
            ("group_header", [2, 1, "other dataset"]),
            ("row_header", [99, "variant"]),
        ):
            with self.subTest(field=field):
                other = copy.deepcopy(second)
                if field in other:
                    other[field] = value
                else:
                    for cell in other["fields"]["metrics"]["cells"]:
                        cell[field] = value
                registry = {
                    (c["library"], c["model"], c["publication_id"], c["id"]): c
                    for c in (first, other)
                }
                with patch.object(evidence, "approved_cards", return_value=registry):
                    self.assertEqual(
                        evidence.comparable_metrics([candidate(first), candidate(other)], {}), []
                    )
