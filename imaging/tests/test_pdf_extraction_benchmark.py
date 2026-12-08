import tempfile
import unittest
from pathlib import Path

from benchmarks import pdf_extraction as audit


class ExtractionBenchmarkTests(unittest.TestCase):
    def test_native_and_scan_share_the_reference_but_only_native_has_a_text_layer(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            audit.prepare(path)
            for name, expected_hits in (("native", 4), ("scan", 0)):
                pages, _ = audit.read_native(path / f"{name}.pdf")
                result = audit.score(pages, name)
                self.assertEqual(len(result["facts"]), 4)
                self.assertEqual(sum(fact["on_page"] for fact in result["facts"]), expected_hits)
                self.assertFalse(result["column_order"])

    def test_wrong_page_and_longer_decimal_do_not_count(self):
        pages = {6: "0.512", 7: "10.512 0.5129 0.444"}
        hits = audit.score(pages, "pranet")["facts"]
        self.assertEqual([field["on_page"] for field in hits], [False, True, False, False])
        self.assertTrue(audit.score({1: "Orchid Violet Amber Coral"}, "scan")["column_order"])
