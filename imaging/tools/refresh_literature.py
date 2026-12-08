"""Refresh the documented timm family bibliographies and the local abstract corpus."""

import argparse
import io
import json
import re
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import arxiv
import timm
from langchain_community.retrievers import ArxivRetriever
from langchain_community.utilities.pubmed import PubMedAPIWrapper

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from workshop_ml.catalog import ARXIV, EVIDENCE, VERIFIED_DOIS

# This publication is openly licensed. Include attribution alongside its abstract.
PUBMED = {
    "35840566": {
        "title": "The Medical Segmentation Decathlon",
        "authors": "Michela Antonelli et al.",
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "license_source": "https://pmc.ncbi.nlm.nih.gov/articles/pmid/35840566/",
    }
}


def documentation():
    version = timm.__version__
    request = urllib.request.Request(
        f"https://codeload.github.com/huggingface/pytorch-image-models/zip/refs/tags/v{version}",
        headers={"User-Agent": "AIMER2027-literature"},
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        archive = zipfile.ZipFile(io.BytesIO(response.read()))
    families = {}
    with archive:
        for path in sorted(archive.namelist()):
            if "/hfdocs/source/models/" not in path or not path.endswith(".mdx"):
                continue
            body = archive.read(path).decode()
            section = re.search(r"^## Architectures\s*\n(.*?)(?=^## |\Z)", body, re.M | re.S)
            papers = re.search(r"^## Papers\s*\n(.*?)(?=^## |\Z)", body, re.M | re.S)
            if section:
                names = re.findall(r"^\|\s*`([^\x60]+)`\s*\|", section[1], re.M)
                if names:
                    paper_section = papers[1] if papers else ""
                    refs = set(ARXIV.findall(paper_section))
                    refs.update(doi for doi in VERIFIED_DOIS if f"({doi})" in paper_section)
                    families[Path(path).stem] = {
                        "models": sorted(set(names)),
                        "papers": sorted(refs),
                    }
    if not families:
        raise ValueError("No architecture table found in the tagged timm documentation")
    return {"version": version, "families": families}


class ArticleIdsRetriever(ArxivRetriever):
    """Use arxiv.Client.results, the supported API in arxiv.py 4."""

    def _fetch_results(self, query):
        search = arxiv.Search(id_list=query.split(), max_results=self.top_k_results)
        return arxiv.Client(page_size=self.top_k_results).results(search)


def arxiv_records(identifiers):
    retriever = ArticleIdsRetriever(top_k_results=20, get_full_documents=False)
    records = {}
    for start in range(0, len(identifiers), 20):
        if start:
            time.sleep(3)
        batch = identifiers[start : start + 20]
        for doc in retriever.invoke(" ".join(batch)):
            uri = doc.metadata.get("Entry ID", "")
            match = re.fullmatch(r"https?://arxiv\.org/abs/(\d{4}\.\d{4,5})(v\d+)?", uri)
            if match and match[1] in batch and doc.page_content.strip():
                records[match[1]] = {
                    "source": "arxiv",
                    "title": " ".join(doc.metadata["Title"].split()),
                    "abstract": " ".join(doc.page_content.split()),
                    "authors": doc.metadata["Authors"],
                    "version": match[2] or "",
                    "updated": str(doc.metadata["Published"]),
                }
        if not any(pid in records for pid in batch):
            raise RuntimeError(f"No arXiv metadata returned for batch starting {batch[0]}")
    return records


def pubmed_records():
    result = {}
    for pmid, citation in PUBMED.items():
        # A reviewed PMID can go directly to Entrez EFetch.
        article = PubMedAPIWrapper().retrieve_article(pmid, "")
        if (
            str(article["uid"]) != pmid
            or not article["Summary"].strip()
            or article["Title"].rstrip(".").casefold() != citation["title"].casefold()
        ):
            raise RuntimeError(f"PubMed did not return the expected record {pmid}")
        result["pmid:" + pmid] = {
            **citation,
            "source": "pubmed",
            "abstract": article["Summary"].strip(),
            "updated": str(article["Published"]),
        }
    return result


def write_json(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    temporary.replace(path)


def update_catalog(output, docs):
    """Keep the previous corpus and resolve newly documented identifiers before publishing the version."""
    titles = json.loads((output / "papers.json").read_text(encoding="utf-8"))
    corpus = json.loads((output / "articles.json").read_text(encoding="utf-8"))
    references = {pid for family in docs["families"].values() for pid in family["papers"]}
    new = {
        pid
        for pid in references - titles.keys() - corpus["articles"].keys()
        if re.fullmatch(r"\d{4}\.\d{4,5}", pid)
    }
    incoming = arxiv_records(sorted(new)) if new else {}
    if incoming.keys() != new:
        raise RuntimeError(
            "New timm references could not all be resolved. Previous catalogue retained."
        )
    titles.update({pid: record["title"] for pid, record in incoming.items()})
    titles.update({doi: title for doi, title in VERIFIED_DOIS.items() if doi in references})
    corpus["articles"].update(incoming)
    corpus["unresolved"] = sorted(set(corpus["unresolved"]) - incoming.keys())
    write_json(output / "papers.json", titles)
    write_json(output / "articles.json", corpus)
    write_json(output / "timm-docs.json", docs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=EVIDENCE)
    parser.add_argument(
        "--catalog-only",
        action="store_true",
        help="Refresh timm families and newly documented publications in the existing corpus",
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    titles = json.loads((EVIDENCE / "papers.json").read_text(encoding="utf-8"))
    docs = documentation()
    if args.catalog_only:
        update_catalog(args.output, docs)
        print(f"Refreshed timm {docs['version']} and {len(docs['families'])} documented families")
        return
    ids = {pid for pid in titles if re.fullmatch(r"\d{4}\.\d{4,5}", pid)}
    ids.update(
        pid
        for f in docs["families"].values()
        for pid in f["papers"]
        if re.fullmatch(r"\d{4}\.\d{4,5}", pid)
    )
    records = arxiv_records(sorted(ids))
    records.update(pubmed_records())
    missing = sorted(ids - records.keys())
    previous = args.output / "articles.json"
    if (
        previous.exists()
        and json.loads(previous.read_text(encoding="utf-8"))["articles"].keys() - records.keys()
    ):
        raise RuntimeError("Refresh incomplete. Previous corpus retained.")
    write_json(args.output / "timm-docs.json", docs)
    write_json(previous, {"articles": records, "unresolved": missing})
    print(
        f"{len(docs['families'])} timm families, {len(records)} articles, {len(missing)} unresolved IDs"
    )


if __name__ == "__main__":
    main()
