"""Prepare and compare two local reviews of claims in frozen workshop summaries."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from workshop_ml.profile_summary import unique_fields

ANSWER_TYPES = ("generated", "extractive", "warming")
EMPTY_TYPES = ("no_evidence", "unavailable")


def nonempty(value):
    return isinstance(value, str) and value.strip()


def claim_sheet(row):
    """Hide the response mode and source metadata from the rating form."""
    if not isinstance(row, dict) or not nonempty(row.get("text")):
        raise ValueError("Expected a non-empty statement")
    citations = row.get("citations")
    if not isinstance(citations, list) or not all(
        isinstance(c, dict) and nonempty(c.get("quote")) for c in citations
    ):
        raise ValueError("Expected a list of cited passages")
    return {
        "text": row["text"],
        "supported": None if citations else False,
        "citations": [{"quote": c["quote"], "contributes": None} for c in citations],
    }


def template(answers):
    if not isinstance(answers, list) or not answers:
        raise ValueError("Expected a non-empty set of results")
    cases = {}
    for answer in answers:
        if not isinstance(answer, dict) or not nonempty(answer.get("id")):
            raise ValueError("Expected a local question identifier")
        key = answer["id"].strip()
        if key in cases:
            raise ValueError("Repeated question identifier")
        status = answer.get("status")
        rows = answer.get("statements")
        if (
            status not in ANSWER_TYPES + EMPTY_TYPES
            or not isinstance(rows, list)
            or bool(rows) != (status in ANSWER_TYPES)
        ):
            raise ValueError("Inconsistent status and statements")
        cases[key] = [claim_sheet(row) for row in rows]
    frozen = json.dumps(answers, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return {"version": 1, "sha256": hashlib.sha256(frozen.encode()).hexdigest(), "cases": cases}


def vote(record, key):
    value = record[key]
    if value is not None and type(value) is not bool:
        raise ValueError("Each judgment must be true, false or null")
    return value


def validate(sheet, blank):
    """Only allow votes to change. Check the exact text and citation order as well."""
    if (
        not isinstance(sheet, dict)
        or sheet.keys() != blank.keys()
        or type(sheet["version"]) is not int
        or sheet["version"] != blank["version"]
        or sheet["sha256"] != blank["sha256"]
        or not isinstance(sheet["cases"], dict)
        or sheet["cases"].keys() != blank["cases"].keys()
    ):
        raise ValueError("Review does not match the frozen set of answers")
    for key, originals in blank["cases"].items():
        rows = sheet["cases"][key]
        if not isinstance(rows, list) or len(rows) != len(originals):
            raise ValueError("Incomplete review form")
        for row, original in zip(rows, originals, strict=True):
            if (
                not isinstance(row, dict)
                or row.keys() != original.keys()
                or row["text"] != original["text"]
                or not isinstance(row["citations"], list)
                or len(row["citations"]) != len(original["citations"])
            ):
                raise ValueError("Statement changed in review")
            if vote(row, "supported") is not False and not row["citations"]:
                raise ValueError("An uncited statement must remain unsupported")
            for ref, source in zip(row["citations"], original["citations"], strict=True):
                if (
                    not isinstance(ref, dict)
                    or ref.keys() != source.keys()
                    or ref["quote"] != source["quote"]
                ):
                    raise ValueError("Citation changed in review")
                vote(ref, "contributes")


def tally(pairs):
    """Expose the complete denominators even when ratings are missing."""

    def reader(index):
        values = [pair[index] for pair in pairs if pair[index] is not None]
        yes = sum(values)
        return {
            "yes": yes,
            "no": len(values) - yes,
            "missing": len(pairs) - len(values),
            "fraction_among_rated": yes / len(values) if values else None,
        }

    both = [(a, b) for a, b in pairs if a is not None and b is not None]
    return {
        "total": len(pairs),
        "reader_a": reader(0),
        "reader_b": reader(1),
        "both_rated": len(both),
        "disagreements": sum(a != b for a, b in both),
    }


def compare(answers, first, second):
    blank = template(answers)
    for sheet in (first, second):
        validate(sheet, blank)
    modes = {}
    for status in ANSWER_TYPES:
        claims, refs = [], []
        uncited = 0
        for answer in answers:
            if answer["status"] != status:
                continue
            key = answer["id"].strip()
            for a, b in zip(first["cases"][key], second["cases"][key], strict=True):
                if not a["citations"]:
                    uncited += 1
                    continue
                claims.append((a["supported"], b["supported"]))
                refs.extend(
                    (x["contributes"], y["contributes"])
                    for x, y in zip(a["citations"], b["citations"], strict=True)
                )
        # A statement without citations is unsupported by definition. It contributes
        # to coverage, but cannot create artificial agreement between reviewers.
        support = tally(claims)
        for reader in ("reader_a", "reader_b"):
            votes = support[reader]
            denominator = votes["yes"] + votes["no"] + uncited
            votes["coverage_denominator"] = denominator
            votes["coverage_including_uncited"] = (
                votes["yes"] / denominator if denominator else None
            )
        modes[status] = {
            "statements": len(claims) + uncited,
            "uncited": uncited,
            "support_of_cited_statements": support,
            "contribution_of_citations": tally(refs),
        }
    statuses = Counter(a["status"] for a in answers)
    return {
        "version": 1,
        "questions": len(answers),
        "responses": {k: statuses[k] for k in ANSWER_TYPES + EMPTY_TYPES},
        "by_status": modes,
    }


def load(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_fields)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("answers", type=Path)
    parser.add_argument("--reviews", type=Path, nargs=2, metavar=("FIRST", "SECOND"))
    args = parser.parse_args(argv)
    answers = load(args.answers)
    if args.reviews:
        first, second = args.reviews
        if first.samefile(second):
            parser.error("Provide two separate review files")
        report = compare(answers, load(first), load(second))
    else:
        report = template(answers)
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
