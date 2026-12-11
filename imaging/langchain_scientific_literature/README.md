# LangChain Scientific Literature

Search journal articles in Europe PMC, DOAJ and OpenAlex, or look up editorial notices for an article DOI in Crossref. Each retriever returns LangChain `Document` objects. These integrations are maintained by the AIMER project.

## Installation

Install in a Python 3.11 or later environment.

```sh
python -m pip install langchain-scientific-literature
```

To install from an AIMER checkout, run this command from the repository root.

```sh
python -m pip install ./imaging/langchain_scientific_literature
```

## Find articles

Use the same query to compare the three sources. Each document includes a title, stable URL, source, native identifier, publication date, and editorial status. DOI and PMID are populated when available. `page_content` contains the abstract when available and otherwise contains the title.

```python
from langchain_scientific_literature import DOAJRetriever, EuropePMCRetriever, OpenAlexRetriever

query = "medical image segmentation"
europe_pmc = EuropePMCRetriever(top_k=3).invoke(query)
doaj = DOAJRetriever(top_k=3).invoke(query)
openalex = OpenAlexRetriever(top_k=3, recent=True).invoke(query)

for article in europe_pmc + doaj + openalex:
    print(article.metadata["source"], article.metadata["title"], article.metadata["url"])
```

`top_k` defaults to 4 and accepts values from 1 to 50. Europe PMC searches PubMed and PubMed Central journal articles. DOAJ searches its article index. OpenAlex searches journal articles and labels a record `doaj_indexed` when the work itself is in the DOAJ article index. With `recent=True`, Europe PMC and OpenAlex request publication-date order, and DOAJ requests index-date order. Set the optional `OPENALEX_API_KEY` environment variable to use your own OpenAlex quota. [OpenAlex authentication](https://help.openalex.org/api/authentication/)

## Look up notices for an article

Pass the original article DOI or its DOI resolver URL to Crossref. This example retrieves a registered retraction.

```python
from langchain_scientific_literature import CrossrefUpdatesRetriever

notices = CrossrefUpdatesRetriever().invoke("10.1177/1758835919874651")
for notice in notices:
    print(notice.metadata["original_doi"], notice.metadata["update_type"], notice.metadata["url"])
```

Each notice carries the affected article DOI in `original_doi`, the notice or replacement DOI in `doi`, and the asserted relationship in `update_type`. An empty result means Crossref supplied no matching notices for that DOI. Explicit retractions are returned first. [Crossref update metadata](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/)
