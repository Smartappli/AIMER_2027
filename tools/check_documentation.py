"""Verify topic parity, language navigation, diagrams and local links in the workshop guides."""

import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

DOCS = Path(__file__).resolve().parents[1] / "docs"
LANGUAGES = ("en", "fr", "nl", "de")
FENCE = re.compile(r"^```[^\n]*\n.*?^```[ \t]*$", re.MULTILINE | re.DOTALL)
LINK = re.compile(r"\]\(([^ )]+)\)")
MORE_LABS = ("planes", "tiles", "boxes", "agreement", "coverage", "federated", "quorum", "topic")
LAB_SERIES = {
    "more-labs.md": (9, MORE_LABS),
    "advanced-labs.md": (
        17,
        (
            "polarity",
            "geometry",
            "occlusion",
            "inventory",
            "subjects",
            "bootstrap",
            "protocol",
            "search",
        ),
    ),
    "audit-labs.md": (
        25,
        ("stitch", "crop", "paired", "target", "balance", "fixed", "cell", "citation"),
    ),
}
SOLUTION = re.compile(r"<details>\s*<summary>([^<]+)</summary>(.*?)</details>", re.DOTALL)


def folder(language):
    return DOCS if language == "en" else DOCS / language


def study_counts():
    registry = DOCS.parent / "imaging" / "evidence" / "study-cards.json"
    papers = json.loads(registry.read_text(encoding="utf-8"))
    models = [tuple(study["model"]) for paper in papers for study in paper["studies"]]
    return [len(models), len(set(models)), len({p["id"] for p in papers if p["studies"]})]


def check_more_labs(path, source, language):
    """Keep each translated task paired with its browser link, command and solution."""
    start, slugs = LAB_SERIES[path.name]
    parts = re.split(r"^## (\d+)\. ", source, flags=re.MULTILINE)
    if parts[1::2] != [str(number) for number in range(start, start + len(slugs))]:
        return [f"{path}: expected labs {start}–{start + len(slugs) - 1} in order"]
    problems = []
    if any("drift-lab.html#" in link for link in LINK.findall(parts[0])):
        problems.append(f"{path}: place each lab link in its numbered section")
    for slug, section in zip(slugs, parts[2::2], strict=True):
        prose = FENCE.sub("", section)
        url = f"https://smartappli.github.io/AIMER_2027/drift-lab.html#{language}/{slug}"
        if [link for link in LINK.findall(prose) if "drift-lab.html" in link] != [url]:
            problems.append(f"{path}: expected one link to {url}")
        command = f"uv run --locked --only-group demo python -m benchmarks.practicals {slug}"
        if [block.splitlines()[1:-1] for block in FENCE.findall(section)] != [[command]]:
            problems.append(f"{path}: expected the command {command}")
        solution = SOLUTION.search(prose)
        tags = re.findall(r"</?(?:details|summary)\b[^>]*>", prose)
        if (
            tags != ["<details>", "<summary>", "</summary>", "</details>"]
            or not solution
            or not all(text.strip() for text in solution.groups())
        ):
            problems.append(f"{path}: expected a collapsible solution with a summary for {slug}")
    return problems


def table_readings(source):
    """Keep row order, numbers and hash prefixes consistent across the printed worksheets."""
    return [
        re.findall(r"\b[a-f0-9]{8}\b|-?\d+(?:\.\d+)?", line.replace(",", "."))
        for line in source.splitlines()
        if line.startswith("|")
    ]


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
            elif name in LAB_SERIES:
                problems.extend(check_more_labs(path, source, language))
                if name in ("advanced-labs.md", "audit-labs.md") and table_readings(
                    source
                ) != table_readings(english):
                    problems.append(f"{path}: worksheet readings differ across languages")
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
                # The lab fallback is served from docs/ alone on GitHub Pages.
                if name in ("drift-lab.md", *LAB_SERIES) and not dest.is_relative_to(DOCS):
                    problems.append(f"{path}: {url} points outside the GitHub Pages site")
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
