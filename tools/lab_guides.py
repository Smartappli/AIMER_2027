"""Build the offline HTML guides from the translated Markdown files.

Run ``uv run --locked python tools/lab_guides.py`` after editing a guide.
The checked-in output works from a local copy and under the Pages project path.
"""

import argparse
import json
import re
from dataclasses import dataclass
from html import escape
from pathlib import Path

from markdown_it import MarkdownIt

DOCS = Path(__file__).resolve().parents[1] / "docs"
PAGES = "https://smartappli.github.io/AIMER_2027/"
ONLINE = "https://github.com/Smartappli/AIMER_2027/blob/main/docs/"
GUIDES = {
    "drift-lab.md": "labs-1-8.html",
    "more-labs.md": "labs-9-16.html",
    "advanced-labs.md": "labs-17-24.html",
    "audit-labs.md": "labs-25-32.html",
}
INTERACTIVE = {"advanced-labs.md": "advanced", "audit-labs.md": "audit"}
SOLUTION = re.compile(r"<details>\s*<summary>([^<]+)</summary>(.*?)</details>", re.DOTALL)
MARKDOWN = MarkdownIt("commonmark", {"html": False}).enable("table")


@dataclass(frozen=True)
class Labels:
    language: str
    languages: str
    skip: str
    menu: str
    contents: str
    note: str


LABELS = {
    "fr": Labels(
        "Français",
        "Langues",
        "Aller au guide",
        "Tous les TP",
        "Sommaire",
        "Vous pouvez lire les consignes et déplier les corrigés sans JavaScript. "
        "Les réglages interactifs et le carnet nécessitent JavaScript.",
    ),
    "en": Labels(
        "English",
        "Languages",
        "Skip to guide",
        "All labs",
        "Contents",
        "You can read the instructions and open the solutions without JavaScript. "
        "The interactive controls and notebook require JavaScript.",
    ),
    "nl": Labels(
        "Nederlands",
        "Talen",
        "Naar de handleiding",
        "Alle practica",
        "Inhoud",
        "U kunt de opdrachten lezen en de uitwerkingen openen zonder JavaScript. "
        "Voor de interactieve instellingen en het werkboek hebt u JavaScript nodig.",
    ),
    "de": Labels(
        "Deutsch",
        "Sprachen",
        "Zur Anleitung",
        "Alle Aufgaben",
        "Inhalt",
        "Sie können die Aufgaben lesen und die Lösungen ohne JavaScript aufklappen. "
        "Die interaktiven Einstellungen und das Protokoll erfordern JavaScript.",
    ),
}


def folder(language):
    return "" if language == "en" else language + "/"


def guide_link(href, language):
    """Use local HTML for the labs, rendered GitHub pages for other Markdown guides."""
    if href in GUIDES:
        return GUIDES[href]
    if href in ("first-visit.md", "knowledge.md", "README.md"):
        return ONLINE + folder(language) + href
    if href.startswith(PAGES + "drift-lab.html#"):
        return ("../" if folder(language) else "") + href.removeprefix(PAGES)
    return href


def render_markdown(text, language):
    tokens = MARKDOWN.parse(text)
    for token in tokens:
        for child in token.children or ():
            if child.type == "link_open":
                href = str(child.attrGet("href"))
                child.attrSet("href", guide_link(href, language))
    return MARKDOWN.renderer.render(tokens, MARKDOWN.options, {}).strip()


def render_guide(language, source, start):
    root = DOCS / folder(language)
    prefix = "../" if folder(language) else ""
    labels = LABELS[language]
    raw = (root / source).read_text(encoding="utf-8")
    heading, _, body = raw.split("\n\n", 2)  # Replace the Markdown language row with a nav.
    title = escape(heading.removeprefix("# "))
    intro, *labs, notes = re.split(r"^## ", body, flags=re.MULTILINE)
    if len(labs) != 8:
        raise ValueError(f"{language}/{source} needs eight exercises followed by notes")

    nav = []
    for code, other in LABELS.items():
        current = ' aria-current="page"' if code == language else ""
        target = prefix + folder(code) + GUIDES[source]
        nav.append(
            f'<a lang="{code}" hreflang="{code}" href="{target}"{current}>{other.language}</a>'
        )
    contents = []
    sections = []
    shortcuts = []
    messages = {}
    for number, lab in enumerate(labs, start):
        heading, _, content = lab.partition("\n")
        parts = SOLUTION.split(content)
        if not heading.startswith(f"{number}. ") or len(parts) != 4 or not parts[2].strip():
            raise ValueError(f"{language}/{source} needs a title and solution for lab {number}")
        anchor = f"lab-{number}"
        name = escape(heading.split(". ", 1)[1])
        contents.append(f'<li><a href="#{anchor}">{name}</a></li>')
        # Only reproduce the expected native disclosure, never arbitrary raw HTML.
        task, summary, answer, tail = parts
        # The first exercise already targets the language menu itself (#fr/swap, etc.).
        if number != 1:
            pattern = re.escape(PAGES + f"drift-lab.html#{language}/") + r"([a-z-]+)\)"
            matches = re.findall(pattern, task)
            if len(matches) != 1:
                raise ValueError(f"{language}/{source} needs one link for lab {number}")
            slug = matches[0]
            if source in INTERACTIVE:
                # Share the plain-language task, hint and answer with the interactive page.
                _, goal, hint, _ = task.strip().split("\n\n", 3)
                if not hint.startswith("> "):
                    raise ValueError(f"{language}/{source} needs a hint for lab {number}")
                messages[slug] = [
                    heading.split(". ", 1)[1],
                    goal,
                    hint.removeprefix("> "),
                    answer.strip().split("\n\n", 1)[0],
                ]
            target = folder(language) + GUIDES[source] + "#" + anchor
            shortcuts.append(f'<a id="{language}/{slug}" href="{target}">{number}. {name}</a>')
        sections.append(f"""<section class="lab" id="{anchor}">
<h2>{number}. {name}</h2>
{render_markdown(task, language)}
<details>
<summary>{escape(summary)}</summary>
{render_markdown(answer, language)}
</details>
{render_markdown(tail, language)}
<a class="back-top" href="#contents">↑ {labels.contents}</a>
</section>""")

    back = (
        f'<a class="guide-back" href="{prefix}drift-lab.html#{language}/swap">← {labels.menu}</a>'
    )
    siblings = []
    for sibling, target in GUIDES.items():
        if sibling != source:
            first = (root / sibling).read_text(encoding="utf-8").splitlines()[0]
            siblings.append(f'<a href="{target}">{escape(first.removeprefix("# "))}</a>')
    html = f"""<!doctype html>
<!-- Generated from {source} by tools/lab_guides.py -->
<html lang="{language}">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="referrer" content="no-referrer">
    <title>{title} · AIMER2027</title>
    <link rel="stylesheet" href="{prefix}visite.css">
    <link rel="stylesheet" href="{prefix}lab-guide.css">
</head>
<body>
<a class="skip" href="#guide">{labels.skip}</a>
<header class="masthead">
    <a class="brand" href="index.html">AIMER<span>2027</span></a>
    <nav id="languages" aria-label="{labels.languages}">
        {"\n        ".join(nav)}
    </nav>
</header>
<main id="guide">
{back}
<h1>{title}</h1>
<p class="guide-note">{labels.note}</p>
<nav class="lab-contents" id="contents" aria-label="{labels.contents}">
<ol start="{start}">
{"\n".join(contents)}
</ol>
</nav>
{render_markdown(intro, language)}
{"\n".join(sections)}
<section class="notes">
{render_markdown("## " + notes, language)}
</section>
</main>
<footer>
    {back}
    {"\n    ".join(siblings)}
</footer>
</body>
</html>
"""
    return html, shortcuts, messages


def pages():
    menu = DOCS / "drift-lab.html"
    html = menu.read_text(encoding="utf-8")
    translations = {source: {} for source in INTERACTIVE}
    for language in LABELS:
        links = []
        for index, (source, target) in enumerate(GUIDES.items()):
            page, shortcuts, messages = render_guide(language, source, 8 * index + 1)
            if source in INTERACTIVE:
                translations[source][language] = messages
            yield DOCS / folder(language) / target, page
            links.extend(shortcuts)
        opening = f'<div data-labs="{language}">'
        before, marker, rest = html.partition(opening)
        _, end, after = rest.partition("</div>")
        if not marker or not end:
            raise ValueError(f"Missing {opening} container in {menu.name}")
        items = "".join(f"\n                {link}" for link in links)
        html = before + marker + items + "\n            " + end + after
    yield menu, html
    for source, key in INTERACTIVE.items():
        content = json.dumps(translations[source], ensure_ascii=False, indent=4)
        yield (
            DOCS / f"practical-{key}-text.js",
            (
                f"// Generated from {source} by tools/lab_guides.py\n"
                f"window.{key.upper()}_TEXT = {content};\n"
            ),
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Report stale or missing guides and translations"
    )
    args = parser.parse_args()
    stale = []
    for output, page in pages():
        if output.is_file() and output.read_text(encoding="utf-8") == page:
            continue
        if args.check:
            stale.append(str(output.relative_to(DOCS)))
        else:
            output.write_text(page, encoding="utf-8", newline="\n")
    if stale:
        raise SystemExit(
            f"Missing or outdated guides or translations: {', '.join(stale)}. Run uv run --locked python tools/lab_guides.py"
        )


if __name__ == "__main__":
    main()
