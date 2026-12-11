import re
import unittest

from workshop_ml.pdf_evidence import SECTION_KEYWORDS, evidence_sentences, section_changes


class EvidenceSentencesTests(unittest.TestCase):
    def test_swin_clipped_numbered_references_without_heading(self):
        body = (
            "ang, Xiaojie Chu, Yudong Liu, Yongtao Wang, and Haibin Ling. "
            "A composite backbone network architecture for object detection, 2021. "
            "7 [44] Tsung-Yi Lin, Michael Maire, Serge Belongie, and C Lawrence Zitnick. "
            "Microsoft coco: Common objects in context. "
            "In European conference on computer vision, pages 740–755. Springer, 2014. "
            "6 [47] Ze Liu, Jia Ning, Yue Cao, Zheng Zhang, Stephen Lin, and Han Hu. "
            "Video swin transformer, 2021. 2, 7"
        )
        self.assertEqual(list(evidence_sentences(body)), [])

    def test_body_inline_citations_survive_mixed_chunk(self):
        findings = ["The windows connect across layers [18].", "Smith et al. [3] found a gain."]
        for boundary in ("References [1] J. Liu", "3. Bibliography: Smith", "[12] Ze Liu, X. Li"):
            with self.subTest(boundary=boundary):
                body = " ".join([*findings, boundary, "et al. A much stronger model."])
                self.assertEqual(list(evidence_sentences(body)), findings)

    def test_numbered_cohorts_preserve_list_markers_and_subsequent_findings(self):
        findings = [
            "The method was tested on two cohorts.",
            "1. Internal Cohort, comprising 500 images.",
            "(2) External Cohort.",
            "[3] Internal Cohort and External Cohort were compared.",
            "The model was validated externally.",
        ]
        for notice in (
            "[3] Jane Doe. A title that looks like a finding. Medical Imaging, 2021.",
            "[3] Jane Doe, A robust method for segmentation. Medical Imaging, 2021.",
            "[3] Doe, Jane. Attention improves segmentation. Medical Imaging, 2021.",
            "[3] Jane Doe, 2021. Attention improves segmentation.",
            "[3] Jane Doe. Attention improves segmentation. J Med Imag. 2021;40(1):1-10.",
            "3. Jane Doe and John Smith. A title that looks like a finding.",
            "[3] J. Doe. A title that looks like a finding.",
        ):
            with self.subTest(notice=notice):
                body = " ".join([*findings, notice])
                self.assertEqual(list(evidence_sentences(body)), findings)

    def test_context_flows_across_pages_and_appendix_resumes_body(self):
        claim = "We retained the same settings for the second cohort."
        body = (
            "The original experiment used this protocol. Works Cited [1] J. Liu. "
            "A title written as a claim. Appendix B. " + claim
        )
        self.assertEqual(
            list(evidence_sentences(body)), ["The original experiment used this protocol.", claim]
        )
        self.assertEqual([state for _, state in section_changes(body)], [True, False])
        self.assertEqual(
            list(evidence_sentences("A title written as a claim.", in_references=True)), []
        )
        self.assertEqual(
            list(
                evidence_sentences(
                    "A title written as a claim. Appendix B. " + claim, in_references=True
                )
            ),
            [claim],
        )

    def test_supported_heading_languages_and_preselection(self):
        for heading in ("Références bibliographiques", "Literaturverzeichnis", "Literatuurlijst"):
            with self.subTest(heading=heading):
                self.assertIsNotNone(re.search(SECTION_KEYWORDS, heading, re.I))
                self.assertEqual(list(section_changes(heading + " [1] Smith A.")), [(0, True)])
        for text in (
            "See Appendix A.",
            "Appendix A describes the setup.",
            "References [3] and [4] agree.",
            "They collected references from the study.",
        ):
            self.assertEqual(list(section_changes(text)), [])

    def test_running_headers_with_page_numbers_and_lowercase_packages(self):
        for body in (
            "TinyViT 15 References 1. fvcore library. The title appears to report a result.",
            "References [1] cc2dataset. The title appears to report a result.",
            "The paper was accepted; References 1. Litjens, G. A short review.",
            "Published at ICLR 2025 REFERENCES William Avery. A short review.",
        ):
            with self.subTest(body=body):
                self.assertEqual([state for _, state in section_changes(body)], [True])
                self.assertEqual(list(evidence_sentences(body)), [])
        prose = "We used 3 references from the trial. References [1] and [2] report the settings."
        self.assertEqual(list(section_changes(prose)), [])
        self.assertEqual(
            list(evidence_sentences(prose)),
            ["We used 3 references from the trial.", "References [1] and [2] report the settings."],
        )

    def test_unnumbered_and_isolated_metadata(self):
        for body in (
            "Video swin transformer, 2021.",
            "An impressive performance increase. In Proceedings of the Workshop on Vision, 2019.",
            "Jane Doe, John Brown, and Jay Young. The protocol is better. Journal of MRI, 2019.",
            "Smith, J. (2019). The protocol is better.",
            "West et al., 2021. A title presented as a claim.",
        ):
            with self.subTest(body=body):
                self.assertEqual(list(evidence_sentences(body)), [])

    def test_unsafe_incomplete_and_oversize_sentences_are_never_cut_into_evidence(self):
        claim = "The internal cohort comprised 500 images."
        body = " ".join(
            [
                "uncated material at the start.",
                claim,
                "85% of images were retained.",
                "The " + "observed cohort size " * 22 + "was small.",
                "The lookup is https://example.com/data.",
                "The cohort definition was truncated",
            ]
        )
        self.assertEqual(list(evidence_sentences(body)), [claim, "85% of images were retained."])
