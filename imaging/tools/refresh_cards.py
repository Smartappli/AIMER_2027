"""Refresh citation metadata from the timm publisher's public model cards."""

import json
import re
import urllib.request
from pathlib import Path
from urllib.parse import urlparse


def main():
    cards = {}
    url = "https://huggingface.co/api/models?author=timm&limit=1000"
    while url:
        if urlparse(url).hostname != "huggingface.co":
            raise ValueError("Unexpected pagination host")
        request = urllib.request.Request(url, headers={"User-Agent": "AIMER2027-research-catalog"})
        with urllib.request.urlopen(request, timeout=45) as response:
            for card in json.load(response):
                if not card["id"].startswith("timm/"):
                    continue
                citations = sorted(
                    {
                        tag[6:]
                        for tag in card.get("tags", [])
                        if re.fullmatch(r"arxiv:\d{4}\.\d{4,5}(?:v\d+)?", tag)
                    }
                )
                if citations:
                    cards[card["id"].removeprefix("timm/")] = citations
            match = re.search(r'<([^>]+)>;\s*rel="next"', response.headers.get("Link", ""))
            url = match.group(1) if match else None
    if not cards:
        raise RuntimeError("No citations downloaded")
    target = Path(__file__).resolve().parents[1] / "evidence" / "timm-cards.json"
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(cards, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    print(
        len(cards), "cards;", len({x for ids in cards.values() for x in ids}), "arXiv identifiers"
    )


if __name__ == "__main__":
    main()
