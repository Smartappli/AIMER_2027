"""Resolve generated statements to the supplied evidence with no service dependencies."""

import re
from copy import deepcopy
from typing import Any

from .descriptors import safe_text

FORMAT: dict[str, Any] = {
    "type": "object",
    "properties": {
        "statements": {
            "type": "array",
            "maxItems": 3,
            "items": {
                "type": "object",
                "properties": {
                    "sources": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "id": {"type": "integer", "minimum": 0},
                                "support": {"type": "string", "minLength": 12, "maxLength": 200},
                            },
                            "required": ["id", "support"],
                            "additionalProperties": False,
                        },
                        "minItems": 1,
                        "maxItems": 3,
                    },
                    "text": {"type": "string", "maxLength": 420},
                },
                "required": ["text", "sources"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["statements"],
    "additionalProperties": False,
}

# Only server-resolved citation entries may identify or link to a source edition.
INLINE_CITATION = re.compile(
    r"\[[^\]]+\]|#page=|/articles/|\b(?:doi|pmid|arxiv|sha256)\s*:|\b10\.\d{4,9}/|"
    r"\bPMC\d+|\b(?:pages?|p{1,2}\.|paginas?|pagina’s|seiten?)\s*\d+|\b(?:v|version\s+)\d+",
    re.I,
)


def format_for_sources(count):
    """Constrain the model's source identifiers to this request's actual excerpts."""
    schema = deepcopy(FORMAT)
    statements = schema["properties"]["statements"]
    statements["maxItems"] = min(3, count)
    sources = statements["items"]["properties"]["sources"]
    sources["maxItems"] = min(3, count)
    sources["items"]["properties"]["id"]["enum"] = list(range(count))
    return schema


def supporting_source(source, citations):
    """Resolve copied words only when they identify the cited passage unambiguously."""
    i, support = source["id"], source["support"]
    if (
        type(i) is not int
        or not 0 <= i < len(citations)
        or not safe_text(support, 200)
        or len(support.strip()) < 12
        or not 3 <= len(support.split()) <= 20
    ):
        raise ValueError("Invalid source or supporting quote")
    support = support.strip()
    pattern = re.compile(r"(?<!\w)" + re.escape(support) + r"(?!\w)")
    matches = [j for j, citation in enumerate(citations) if pattern.search(citation["quote"])]
    if matches != [i]:
        raise ValueError("Supporting quote does not identify the cited passage")
    return i, support


def resolve(answer, citations):
    rows = answer["statements"]
    if not isinstance(rows, list) or len(rows) > 3:
        raise ValueError("Invalid PDF synthesis")
    statements = []
    for row in rows:
        text = row["text"]
        keys = row["sources"]
        if (
            not safe_text(text, 420)
            or not text.strip()
            or INLINE_CITATION.search(text)
            or not isinstance(keys, list)
            or not 1 <= len(keys) <= 3
        ):
            raise ValueError("Invalid PDF statement or source")
        proofs = [supporting_source(source, citations) for source in keys]
        cited = [citations[i] for i in dict.fromkeys(i for i, _ in proofs)]
        numerals = r"\d+(?:[.,]\d+)*"
        stated = set(re.findall(numerals, text.replace(",", ".")))
        quoted = " ".join(support for _, support in proofs).replace(",", ".")
        if not stated.issubset(re.findall(numerals, quoted)):
            raise ValueError("Unattributed number in PDF synthesis")
        statements.append({"text": text.strip(), "citations": cited})
    return {"status": "generated" if statements else "no_evidence", "statements": statements}
