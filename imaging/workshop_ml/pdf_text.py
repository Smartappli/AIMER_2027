"""Extract bounded passages with one-based PDF page references in an isolated process."""

import json
import sys
from contextlib import closing

from pypdfium2 import PdfDocument
from pypdfium2.raw import FPDF_PAGEOBJ_IMAGE

MAX_PAGES = 400
MAX_TEXT = 800_000


def needs_ocr(page, text, body):
    # A running title or a page number can coexist with a full-page raster.
    chars = sum(char.isalnum() for char in body)
    if chars >= 512:
        return False
    left, bottom, right, top = page.get_bbox()
    if chars >= 64:
        margin = (top - bottom) * 0.12
        middle = text.get_text_bounded(left, bottom + margin, right, top - margin)
        if sum(char.isalnum() for char in middle) >= 64:
            return False
    area = (right - left) * (top - bottom)
    covered = 0.0
    for obj in page.get_objects(filter=[FPDF_PAGEOBJ_IMAGE]):
        x0, y0, x1, y1 = obj.get_bounds()
        covered += max(0, min(right, x1) - max(left, x0)) * max(0, min(top, y1) - max(bottom, y0))
        if area > 0 and covered >= 0.30 * area:
            return True
    return False


def inspect_pdf(pdf):
    total = 0
    result = []
    scans = []
    with closing(PdfDocument(pdf)) as document:
        if not 0 < len(document) <= MAX_PAGES:
            raise ValueError("Unsupported PDF length")
        for index in range(len(document)):
            with closing(document[index]) as page, closing(page.get_textpage()) as text:
                total += text.count_chars()
                if total > MAX_TEXT:
                    raise ValueError("PDF text budget exceeded")
                body = " ".join(text.get_text_bounded().replace("\x00", "").split())
                if needs_ocr(page, text, body):
                    scans.append(index + 1)
            for i in range(0, len(body), 1200):
                result.append((index + 1, i // 1200, body[i : i + 1200]))
    return {"passages": result, "scans": scans, "page_count": index + 1}


def passages(pdf):
    return inspect_pdf(pdf)["passages"]


if __name__ == "__main__":
    if sys.platform == "linux":
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (768 * 1024**2, 768 * 1024**2))
        resource.setrlimit(resource.RLIMIT_CPU, (25, 30))
    sys.stdout.buffer.write(
        json.dumps(inspect_pdf(sys.stdin.buffer.read()), ensure_ascii=True).encode()
    )
