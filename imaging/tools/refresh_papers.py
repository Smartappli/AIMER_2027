"""Resolve arXiv identifiers in batches against the primary metadata API."""

import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from workshop_ml.catalog import EVIDENCE, MANET, VERIFIED_DOIS, YOLO, inventory


def main():
    identifiers = sorted(
        {pid for *_, refs in inventory() for pid in refs if re.fullmatch(r"\d{4}\.\d{4,5}", pid)}
    )
    titles = {
        **VERIFIED_DOIS,
        MANET: "MA-Net: A Multi-Scale Attention Network for Liver and Tumor Segmentation",
        YOLO: "Ultralytics object detection",
    }
    for i in range(0, len(identifiers), 25):
        params = urllib.parse.urlencode(
            {"id_list": ",".join(identifiers[i : i + 25]), "max_results": 25}
        )
        req = urllib.request.Request(
            "https://export.arxiv.org/api/query?" + params,
            headers={"User-Agent": "AIMER2027-research-catalog"},
        )
        with urllib.request.urlopen(req, timeout=45) as response:
            xml = ET.parse(response)
        for entry in xml.findall("{http://www.w3.org/2005/Atom}entry"):
            pid = entry.findtext("{http://www.w3.org/2005/Atom}id").rsplit("/", 1)[1]
            title = entry.findtext("{http://www.w3.org/2005/Atom}title")
            titles[re.sub(r"v\d+$", "", pid)] = " ".join(title.split())
        time.sleep(3)
    if not set(identifiers).intersection(titles):
        raise RuntimeError("arXiv metadata unavailable")
    (EVIDENCE / "papers.json").write_text(
        json.dumps(titles, sort_keys=True, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(len(titles), "verified references;", len(set(identifiers) - titles.keys()), "unresolved")


if __name__ == "__main__":
    main()
