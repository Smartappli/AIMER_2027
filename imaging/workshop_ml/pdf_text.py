"""Extract bounded passages with one-based PDF page references in an isolated process."""

import json
import sys
from contextlib import closing

from pypdfium2 import PdfDocument

MAX_PAGES = 400
MAX_TEXT = 800_000


def passages(pdf):
    total = 0
    result = []
    with closing(PdfDocument(pdf)) as document:
        if not 0 < len(document) <= MAX_PAGES:
            raise ValueError("Unsupported PDF length")
        for index in range(len(document)):
            with closing(document[index]) as page, closing(page.get_textpage()) as text:
                total += text.count_chars()
                if total > MAX_TEXT:
                    raise ValueError("PDF text budget exceeded")
                body = " ".join(text.get_text_bounded().replace("\x00", "").split())
            for i in range(0, len(body), 1200):
                result.append((index + 1, i // 1200, body[i : i + 1200]))
    return result


if __name__ == "__main__":
    if sys.platform == "linux":
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (768 * 1024**2, 768 * 1024**2))
        resource.setrlimit(resource.RLIMIT_CPU, (25, 30))
    sys.stdout.buffer.write(
        json.dumps(passages(sys.stdin.buffer.read()), ensure_ascii=True).encode()
    )
