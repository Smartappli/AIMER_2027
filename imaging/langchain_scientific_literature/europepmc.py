"""Europe PMC Articles REST API (https://europepmc.org/RestfulWebService)."""

import re
from collections.abc import Iterator

import httpx
from langchain_core.documents import Document

from .base import ScientificRetriever, clean_text, normalize_doi

EXCLUDED_TYPES = (
    "preprint",
    "editorial",
    "letter",
    "comment",
    "published erratum",
    "retracted publication",
    "retraction of publication",
    "expression of concern",
)


def journal_query(query: str) -> str:
    exclusions = " OR ".join(f'PUB_TYPE:"{kind}"' for kind in EXCLUDED_TYPES)
    return f'({query}) AND (SRC:MED OR SRC:PMC) AND PUB_TYPE:"Journal Article" NOT ({exclusions})'


class EuropePMCRetriever(ScientificRetriever):
    """Search journal articles from PubMed and PubMed Central in Europe PMC."""

    def search(self, client: httpx.Client, query: str) -> Iterator[Document]:
        params = {
            "query": journal_query(query),
            "resultType": "core",
            "format": "json",
            "pageSize": self.top_k,
        }
        if self.recent:
            params["sort"] = "P_PDATE_D desc"
        data = self.get_json(
            client, "https://www.ebi.ac.uk/europepmc/webservices/rest/search", params
        )
        for item in data["resultList"].get("result", [])[: self.top_k]:
            type_list = item.get("pubTypeList") or {}
            types = {kind.lower() for kind in type_list.get("pubType") or []}
            if "journal article" not in types or types.intersection(EXCLUDED_TYPES):
                continue
            source = item.get("source")
            source_id = str(item.get("id") or "")
            pmid = str(item.get("pmid") or "")
            if source == "MED" and re.fullmatch(r"[1-9][0-9]{0,8}", source_id):
                pmid = source_id
                url = f"https://europepmc.org/article/MED/{source_id}"
            elif source == "PMC" and re.fullmatch(r"PMC[1-9][0-9]*", source_id):
                url = f"https://europepmc.org/articles/{source_id}"
            else:
                continue
            title = clean_text(item.get("title"))
            if title:
                yield Document(
                    page_content=clean_text(item.get("abstractText")) or title,
                    metadata={
                        "source": "europepmc",
                        "source_id": source_id,
                        "pmid": pmid if re.fullmatch(r"[1-9][0-9]{0,8}", pmid) else "",
                        "title": title,
                        "published": str(
                            item.get("firstPublicationDate") or item.get("pubYear") or ""
                        ),
                        "doi": normalize_doi(item.get("doi")),
                        "url": url,
                        "editorial_status": "journal_article",
                    },
                )
