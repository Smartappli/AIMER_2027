"""Bounded literature agents. Each source owns its search policy and tool."""

import asyncio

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


async def discover(agent, topic):
    if not (approved := guardrails.public_topic(topic)):
        return {"source": agent.source, "status": "local_only", "publications": []}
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
                return {"source": agent.source, "status": "local_only", "publications": []}
            result = await literature.search_source(agent.source, agent.precise(words))
            if result["status"] == "ok" and not result["publications"] and len(words) > 1:
                result = await literature.search_source(agent.source, agent.broaden(words[:3]))
            return result
    except TimeoutError:
        return {"source": agent.source, "status": "unavailable", "publications": []}


async def arxiv_search(topic):
    return await discover(ArxivAgent(), topic)


async def pubmed_search(topic):
    return await discover(PubMedAgent(), topic)


arxiv_agent = RunnableLambda(arxiv_search, name="arxiv-retrieval-agent")
pubmed_agent = RunnableLambda(pubmed_search, name="pubmed-retrieval-agent")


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
                provider = "pubmed" if pid.startswith("pmid:") else "arxiv"
                if provider == result["source"]:
                    live_papers[pid] = "PubMed" if provider == "pubmed" else "arXiv"
    for candidate in matches:
        candidate["reviewed_studies"] = len(evidence.verified_cards(candidate))
        for reference in candidate["references"]:
            if provider := live_papers.get(reference["id"]):
                reference["also_found_by"] = provider
    return {**context, "matches": matches}


evidence_agent = RunnableLambda(audit, name="evidence-audit-agent")
