"""Select complete source sentences before ranking PDF evidence."""

import re

from .descriptors import safe_text

# Loose, case-insensitive PostgreSQL preselection. Only section_changes() makes
# a structural decision, using the same heading words on the full chunk.
REFERENCE_TITLES = (
    r"references|bibliography|références(?: bibliographiques)?|bibliographie|works cited|"
    r"literature cited|literaturverzeichnis|literatuur(?:lijst)?"
)
APPENDIX_TITLES = (
    r"appendix|appendices|annex(?:e|es)?|anhang|bijlagen?|"
    r"supplement(?:al|ary)? (?:materials?|methods|information)"
)
SECTION_KEYWORDS = f"{REFERENCE_TITLES}|{APPENDIX_TITLES}"

# PDFium flattens lines, so a heading and the first reference can share a sentence.
SECTION_START = r"(?:^|(?<=[.!?;\n])\s*|(?<=\d)\s+)(?:(?:\d+(?:\.\d+)*|[IVX]+)\.?\s+)?"
SECTION = re.compile(
    SECTION_START + r"(?:"
    rf"(?P<references>(?i:{REFERENCE_TITLES}))\b"
    r"(?=\s*(?:$|[:.\n]|(?:\[1\]|1\.)\s+(?!and\b|or\b)\w|"
    r"\[\d+\]\s+[A-ZÀ-Þ]|\d+\.?\s+[A-ZÀ-Þ]|[A-ZÀ-Þ]))"
    rf"|(?i:{APPENDIX_TITLES})\b(?:\s+(?:[A-Z]|\d+)\b)?"
    r"(?=\s*(?:$|[:.\n–-]|[A-ZÀ-Þ][a-zà-ÿA-ZÀ-Þ]+))"
    r"\s*[:.]?\s*)"
)

# Numbered references start with authors. Inline citations such as "[3] found"
# or "reported in [3]." occur in scientific prose and are eligible.
NAME = r"[A-ZÀ-Þ][\w’'\-]*"
FULL_NAME = rf"{NAME}(?:\s+{NAME}){{1,3}}"
INITIAL = r"[A-ZÀ-Þ]\."
LIST_MARKER = r"(?:\[\d+\]|\(\d+\)|\d+\.)"
AUTHORS = (
    rf"(?:{INITIAL}\s*{NAME}|{NAME},\s*{INITIAL}|{NAME}(?:\s+{NAME}){{0,3}}\s+et al\."
    rf"|{FULL_NAME}(?:,\s*(?:and\s+)?|\s+and\s+)(?:{INITIAL}\s*{NAME}|{FULL_NAME})(?=[,.]|\s+et al\.))"
)
NUMBERED_ENTRY = re.compile(
    rf"(?<!\w){LIST_MARKER}\s+(?:(?P<authors>{AUTHORS})|"
    rf"(?:{FULL_NAME}|{NAME},\s*{NAME})(?=[,.]))"
)
AUTHOR_LINE = re.compile(
    rf"(?:{NAME},\s*[A-Z]\.|{NAME}\s+[A-Z]\.\s*[, ]|[A-Z]\.\s*{NAME},|"
    rf"{NAME}\s+{NAME},\s+(?:and\s+)?{NAME}\b|{NAME}\s+et al\.[,(])"
)
PUBLICATION = re.compile(
    r"\b(?:(?:in (?:the )?)?proceedings of|in proc\.|"
    r"in (?:the )?(?:european|international|ieee|acm) (?:conference|workshop|symposium)|"
    r"arxiv\s*[: ]\d|doi\s*:|"
    r"10\.\d{4,9}/|vol\.\s*\d|pp\.\s*\d|pages\s+\d+\s*[–-]\s*\d+)"
    r"|(?:^|[,;(]\s*|(?<=\.)\s+)(?:19|20)\d{2}[a-z]?\)?[.,;:]",
    re.I,
)
SENTENCE_END = re.compile(r"""[.!?]["'»”)]*(?=\s|$)""")
ABBREVIATION = re.compile(r"(?:\b[A-Z]|\b(?i:al|e\.g|i\.e|figs?|eqs?|refs?|vs|dr|prof))\.$")


def section_changes(body):
    """Positions where a bibliography starts or an appendix resumes the body text."""
    for heading in SECTION.finditer(body):
        if heading["references"]:
            yield heading.start(), True
        else:
            yield heading.end(), False


def evidence_sentences(body, *, in_references=False):
    """Yield untouched, bounded source sentences, excluding bibliographic regions."""
    start = 0
    for position, next_state in section_changes(body):
        if not in_references:
            yield from _body_sentences(body[start:position])
        in_references = next_state
        start = position
    if not in_references:
        yield from _body_sentences(body[start:])


def _body_sentences(body):
    entries = list(NUMBERED_ENTRY.finditer(body))
    for index, entry in enumerate(entries):
        # A single full name looks just like a capitalized list label. Require
        # publication details from that entry before treating it as a reference.
        stop = entries[index + 1].start() if index + 1 < len(entries) else len(body)
        if entry["authors"] or PUBLICATION.search(body, entry.end(), stop):
            body = body[: entry.start()]
            break

    start = 0
    sentences = []
    for end in SENTENCE_END.finditer(body):
        sentence = body[start : end.end()].strip()
        if (ABBREVIATION.search(sentence) or re.fullmatch(r"\d+\.", sentence)) and end.end() < len(
            body
        ):
            continue
        sentences.append(sentence)
        start = end.end()

    for index, sentence in enumerate(sentences):
        # A clipped hit may start with the previous entry's title or skip its
        # reference number entirely. Its authors and publication line still
        # identify it, even when the title reads like a sentence.
        if AUTHOR_LINE.match(sentence) and PUBLICATION.search(" ".join(sentences[index:])):
            break
        if PUBLICATION.match(sentence):
            break
        if PUBLICATION.search(sentence):
            continue
        if index + 1 < len(sentences) and PUBLICATION.match(sentences[index + 1]):
            continue
        if (
            len(sentence) >= 12
            and (
                sentence[0].isupper()
                or re.match(rf"\d+(?:[.,]\d+)?%|{LIST_MARKER}\s+[A-ZÀ-Þ]", sentence)
            )
            and safe_text(sentence, 400)
            and not (
                sentence.startswith("ARTICLE ")
                and len(re.findall(r"\b\d+(?:,\d+)+", sentence)) >= 3
            )
        ):
            yield sentence
