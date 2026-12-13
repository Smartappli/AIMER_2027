"""Verify topic parity, language navigation, diagrams and local links in the workshop guides."""

import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

DOCS = Path(__file__).resolve().parents[1] / "docs"
LANGUAGES = ("en", "fr", "nl", "de")
FENCE = re.compile(r"^```[^\n]*\n.*?^```[ \t]*$", re.MULTILINE | re.DOTALL)
LINK = re.compile(r"\]\(([^ )]+)\)")


def folder(language):
    return DOCS if language == "en" else DOCS / language


def study_counts():
    registry = DOCS.parent / "imaging" / "evidence" / "study-cards.json"
    papers = json.loads(registry.read_text(encoding="utf-8"))
    models = [tuple(study["model"]) for paper in papers for study in paper["studies"]]
    return [len(models), len(set(models)), len({p["id"] for p in papers if p["studies"]})]


def check():
    topics = {p.name for p in DOCS.glob("*.md")}
    expected = study_counts()
    problems = []
    for language in LANGUAGES:
        root = folder(language)
        names = {p.name for p in root.glob("*.md")}
        for name in sorted(names ^ topics):
            problems.append(f"{language}/{name}: topic differs from English inventory")
        for name in sorted(names & topics):
            path = root / name
            source = path.read_text(encoding="utf-8")
            if name == "verification.md":
                rows = [s for s in source.splitlines() if "/evidence/study-cards.json)" in s]
                if (
                    len(rows) != 1
                    or list(map(int, re.findall(r"\*\*(\d+)\*\*", rows[0]))) != expected
                ):
                    problems.append(f"{path}: expected cards, models and publications {expected}")
            english = (DOCS / name).read_text(encoding="utf-8")
            if name == "drift-lab.md":
                commands = r"^uv run .+ -m benchmarks\.(?:drift_demo|practicals) .+$"
                examples = re.findall(commands, source, re.MULTILINE)
                if not examples or examples != re.findall(commands, english, re.MULTILINE):
                    problems.append(f"{path}: drift examples differ across languages")
            if source.count("```mermaid") != english.count("```mermaid") or source.count("```") % 2:
                problems.append(f"{path}: missing diagram or unclosed code block")
            if "\u2581" in source:
                problems.append(f"{path}: invalid word separator")
            targets = set()
            for url in LINK.findall(FENCE.sub("", source)):
                parsed = urlsplit(url)
                if parsed.scheme or parsed.netloc:
                    continue
                dest = (
                    (path.parent / unquote(parsed.path)).resolve()
                    if parsed.path
                    else path.resolve()
                )
                if not dest.exists():
                    problems.append(f"{path}: missing {url}")
                targets.add(dest)
            for other in LANGUAGES:
                if language != other and (folder(other) / name).resolve() not in targets:
                    problems.append(f"{path}: missing {other} language link")
    return problems


if __name__ == "__main__":
    errors = check()
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"{len(list(DOCS.glob('*.md')))} topics verified in {len(LANGUAGES)} languages")
