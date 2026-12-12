"""Bounded literature agents. Each source owns its search policy and tool."""

import asyncio
from functools import partial

from langchain_core.runnables import RunnableLambda

from . import adviser, evidence, guardrails, literature


class ArxivAgent:
    source = "arxiv"

    def precise(self, words):
        return " AND ".join(f'abs:"{word}"' for word in words)

    def broaden(self, words):
        return " OR ".join(f'abs:"{word}"' for word in words)


class PubMedAgent:
    source = "pubmed"

    def precise(self, words):
        return " AND ".join(f'"{word}"[Title/Abstract]' for word in words)

    def broaden(self, words):
        return " OR ".join(f'"{word}"[Title/Abstract]' for word in words)


class JournalAgent:
    def __init__(self, source):
        self.source = source

    def precise(self, words):
        return " ".join(words)

    def broaden(self, words):
        return " OR ".join(words)


PROVIDERS = {
    provider.source: provider
    for provider in [
        ArxivAgent(),
        PubMedAgent(),
        *(JournalAgent(s) for s in literature.JOURNAL_RETRIEVERS),
    ]
}


def discovery_providers():
    return [PROVIDERS[s] for s in literature.enabled_sources() if s in PROVIDERS]


def empty_discovery(source, status):
    return {
        "source": source,
        "status": status,
        "publications": [],
        "limit": literature.MAX_RESULTS,
        "attempts": [],
    }


async def discover(agent, topic):
    result = empty_discovery(agent.source, "local_only")
    if not (approved := guardrails.public_topic(topic)):
        return result
    try:
        async with asyncio.timeout(16):
            stop = {
                "a",
                "an",
                "the",
                "of",
                "for",
                "in",
                "on",
                "and",
                "with",
                "de",
                "des",
                "du",
                "et",
                "en",
                "met",
                "und",
                "mit",
                "von",
                "d",
                "by",
            }
            words = list(
                dict.fromkeys(adviser.ALIASES.get(w, w) for w in approved.split() if w not in stop)
            )
            if not words:
                return result
            for strategy in ("precise", "broadened"):
                query = agent.precise(words) if strategy == "precise" else agent.broaden(words[:3])
                attempt = {
                    "strategy": strategy,
                    **literature.search_criteria(agent.source, query),
                    "status": "unavailable",
                }
                result["attempts"].append(attempt)
                response = await literature.search_source(agent.source, query)
                result.update(response)
                attempt["status"] = response["status"]
                if response["status"] != "ok":
                    break
                attempt["count"] = len(response["publications"])
                if attempt["count"] or len(words) == 1:
                    break
    except TimeoutError:
        result["status"] = "unavailable"
    return result


async def arxiv_search(topic):
    return await discover(ArxivAgent(), topic)


async def pubmed_search(topic):
    return await discover(PubMedAgent(), topic)


arxiv_agent = RunnableLambda(arxiv_search, name="arxiv-retrieval-agent")
pubmed_agent = RunnableLambda(pubmed_search, name="pubmed-retrieval-agent")
SEARCH_AGENTS = {
    "arxiv": arxiv_agent,
    "pubmed": pubmed_agent,
    **{
        source: RunnableLambda(
            partial(discover, PROVIDERS[source]), name=f"{source}-retrieval-agent"
        )
        for source in literature.JOURNAL_RETRIEVERS
    },
}


def review_candidates(db, descriptors, candidates, *, include_studies=False):
    query = descriptors["query"]
    if (
        query
        and not descriptors.get("model_only")
        and (include_studies or not any(evidence.verified_cards(c) for c in candidates))
    ):
        extra = evidence.study_lookup(db, descriptors["goal"], query)
        known = {(c["library"], c["model"]) for c in candidates}
        candidates = [*candidates, *(c for c in extra if (c["library"], c["model"]) not in known)]
    # Preserve retrieval order within each evidence tier.
    return sorted(candidates, key=lambda c: not bool(evidence.verified_cards(c)))[:8]


def audit(context):
    matches = [guardrails.output_candidate(candidate) for candidate in context["matches"]]
    live_papers = {}
    for result in context["literature"]:
        if result["status"] == "ok":
            for paper in result["publications"]:
                pid = paper["id"]
                source = result["source"]
                if source in literature.JOURNAL_RETRIEVERS and paper.get("source") == source:
                    if paper.get("editorial_status") != "retracted":
                        live_papers.setdefault(pid.casefold(), literature.LABELS[source])
                    continue
                provider = "pubmed" if pid.startswith("pmid:") else "arxiv"
                if provider == source:
                    live_papers.setdefault(pid.casefold(), literature.LABELS[provider])
    for candidate in matches:
        candidate["reviewed_studies"] = len(evidence.verified_cards(candidate))
        for reference in candidate["references"]:
            if provider := live_papers.get(reference["id"].casefold()):
                reference["also_found_by"] = provider
    return {**context, "matches": matches}


evidence_agent = RunnableLambda(audit, name="evidence-audit-agent")
