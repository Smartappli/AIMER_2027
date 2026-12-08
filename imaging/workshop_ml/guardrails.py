"""Constrain public egress, displayed sources and study provenance."""

import re

from .descriptors import safe_text

# A closed scientific vocabulary is intentionally independent of paper titles and author names.
PUBLIC_WORDS = frozenset(
    """
    a an and by de des du d for in of on the with et met en und von mit
    medical biomedical image images imaging segmentation classification counting count detection
    object instance cell cells nuclei microscopy microscope electron fluorescence pathology
    polyp polyps colon colonoscopy colorectal ultrasound mri ct mrt irm dicom radiography
    lung liver tissue organ tumor tumour nodule histology histopathology annotations masks
    dice iou validation external dataset neural deep learning convolutional network resnet unet yolo
    imagerie médicales médicale polype polypes coloscopie noyaux dénombrement comptage cellules
    microscopie radiographie poumon foie tumeur externe cohorte beeldvorming poliepen segmentatie
    colonoscopie darmspiegelung zellzählung medizinische medizinischen
""".split()
)


def public_topic(topic):
    # Only public vocabulary can cross the institutional boundary. Preserve unknown
    # research phrases for the local retriever and never partially redact and forward them.
    words = topic.casefold().split()
    if not words or len(words) > 16 or not all(word in PUBLIC_WORDS for word in words):
        return ""
    return " ".join(words)


def safe_title(title):
    return safe_text(title, 600) and bool(title.strip())


def append_bounded(buffer, chunk, limit):
    if len(chunk) > limit - len(buffer):
        raise ValueError("Upstream response exceeds the size limit")
    buffer.extend(chunk)


def public_reference(pid):
    from .catalog import MANET, VERIFIED_DOIS, YOLO, publication_url

    if isinstance(pid, str) and (
        re.fullmatch(r"(?:[a-z]+(?:[.-][a-z]+)*/\d{7}|\d{4}\.\d{4,5}|pmid:\d{1,9})", pid)
        or pid in {MANET, YOLO}
        or pid in VERIFIED_DOIS
    ):
        return publication_url(pid)
    return ""


def output_candidate(candidate):
    from . import evidence

    # Database links and suggested URLs never determine where a reviewer is sent.
    refs = []
    for ref in candidate["references"]:
        url = public_reference(ref["id"])
        if not url or not safe_title(ref.get("title")):
            continue
        cards = evidence.bound_studies(candidate, ref)
        clean = {
            key: ref[key]
            for key in (
                "id",
                "title",
                "source",
                "relation",
                "abstract",
                "license",
                "license_source",
                "authors",
                "version",
                "updated",
                "concept_path",
            )
            if key in ref
        }
        clean.update(
            {
                "url": url,
                "studies": cards
                or [
                    evidence.unreviewed(
                        candidate["library"], candidate["model"], ref["id"], ref["title"]
                    )
                ],
            }
        )
        abstract = clean.get("abstract")
        if abstract and not safe_text(" ".join(abstract.split()), 12000):
            clean["abstract"] = ""
        refs.append(clean)
    return {key: candidate[key] for key in ("library", "model", "source")} | {"references": refs}
