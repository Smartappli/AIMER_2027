"""Bounded literature agents. Each source owns its search policy and tool."""

import asyncio

from langchain_core.runnables import RunnableLambda

from . import evidence, guardrails, literature


class ArxivAgent:
    source = "arxiv"

    def broaden(self, words):
        return " OR ".join(f'abs:"{word}"' for word in words)


class PubMedAgent:
    source = "pubmed"

    def broaden(self, words):
        return " OR ".join(f'"{word}"[Title/Abstract]' for word in words)


async def discover(agent, topic):
    if not (approved := guardrails.public_topic(topic)):
        return {"source": agent.source, "status": "local_only", "publications": []}
    try:
        async with asyncio.timeout(16):
            result = await literature.search_source(agent.source, approved)
            words = list(dict.fromkeys(w for w in approved.split() if len(w) > 3))[:3]
            if result["status"] == "ok" and not result["publications"] and len(words) > 1:
                result = await literature.search_source(agent.source, agent.broaden(words))
            return result
    except TimeoutError:
        return {"source": agent.source, "status": "unavailable", "publications": []}


async def arxiv_search(topic):
    return await discover(ArxivAgent(), topic)


async def pubmed_search(topic):
    return await discover(PubMedAgent(), topic)


arxiv_agent = RunnableLambda(arxiv_search, name="arxiv-retrieval-agent")
pubmed_agent = RunnableLambda(pubmed_search, name="pubmed-retrieval-agent")


def review_candidates(db, descriptors, candidates):
    query = descriptors["query"]
    if (
        query
        and not descriptors.get("model_only")
        and not any(evidence.verified_cards(c) for c in candidates)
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
