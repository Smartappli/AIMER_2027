"""ASGI evidence service. Only public bibliography and task descriptors enter retrieval."""

import asyncio
import json
import os

import httpx
import psycopg
from langchain_core.runnables import RunnableLambda
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route

from . import literature, terminology
from .observability import trace_config
from .retrieval import CatalogUnavailable, retrieve

TEXT = {
    "fr": {
        "segmentation": "Avec des masques binaires, comparez les décodeurs SMP avec le même encodeur timm. Mesurez Dice par patient et par établissement.",
        "classification": "Pour des étiquettes par image, comparez les encodeurs timm avec une séparation par patient et une validation dans un autre établissement.",
        "count": "Pour distinguer les objets qui se touchent, annotez chaque instance avec une boîte ou un polygone. Mesurez l’erreur absolue de comptage par champ et les objets manqués.",
        "volume": "Le pipeline travaille par coupe. Un dénombrement d’objets en 3D exige une association entre coupes.",
        "slide": "Évaluez les doublons en bordure des tuiles et validez les comptes à l’échelle de la lame.",
        "2d": "Conservez le même repère pour les pixels et les annotations.",
        "none": "Les sources retrouvées ne permettent pas de recommander ce modèle pour ce protocole.",
    },
    "en": {
        "segmentation": "With binary masks, compare SMP decoders using the same timm encoder. Measure Dice per patient and hospital.",
        "classification": "For image labels, compare timm encoders using patient-level splits and validation at another hospital.",
        "count": "For touching objects, label each instance with a box or polygon. Measure absolute count error per field and missed objects.",
        "volume": "The pipeline operates per slice. Counting 3D objects requires linking instances across slices.",
        "slide": "Check duplicates at tile boundaries and validate counts per slide.",
        "2d": "Keep pixels and annotations on the same grid.",
        "none": "The retrieved sources do not support a recommendation for this model and protocol.",
    },
    "nl": {
        "segmentation": "Vergelijk bij binaire maskers SMP-decoders met dezelfde timm-encoder. Meet de Dice-score per patiënt en ziekenhuis.",
        "classification": "Vergelijk voor beeldlabels timm-encoders met een splitsing per patiënt en validatie in een ander ziekenhuis.",
        "count": "Annoteer elk afzonderlijk object met een kader of polygoon. Meet de absolute telfout per beeldveld en de gemiste objecten.",
        "volume": "De verwerking gebeurt per doorsnede. Voor 3D-tellingen moeten objecten tussen doorsneden worden gekoppeld.",
        "slide": "Controleer dubbeltellingen aan tegelranden en valideer de aantallen per coupe.",
        "2d": "Gebruik hetzelfde pixelraster voor beeld en annotatie.",
        "none": "De gevonden bronnen ondersteunen geen aanbeveling voor dit model en protocol.",
    },
    "de": {
        "segmentation": "Vergleichen Sie bei Binärmasken SMP-Decoder mit demselben timm-Encoder. Messen Sie Dice pro Patient und Krankenhaus.",
        "classification": "Vergleichen Sie für Bildlabels timm-Encoder mit einer Aufteilung nach Patienten und einer Validierung in einem anderen Krankenhaus.",
        "count": "Markieren Sie jede Instanz mit einem Rahmen oder Polygon. Messen Sie den absoluten Zählfehler pro Bildfeld und die übersehenen Objekte.",
        "volume": "Die Verarbeitung erfolgt schichtweise. Eine 3D-Zählung erfordert die Zuordnung zwischen Schichten.",
        "slide": "Prüfen Sie Doppelzählungen an Kachelgrenzen und validieren Sie die Anzahl pro Objektträger.",
        "2d": "Verwenden Sie dasselbe Pixelraster für Bilder und Annotationen.",
        "none": "Die gefundenen Quellen stützen keine Empfehlung für dieses Modell und Protokoll.",
    },
}


def lookup(descriptors):
    goal, query = descriptors["goal"], descriptors["query"]
    diagnostics = {"graph_status": "not_requested"}
    with terminology.connect() as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        matches = retrieve(
            db,
            goal,
            query,
            model_only=descriptors.get("model_only", False),
            diagnostics=diagnostics,
        )
        if query and not matches and goal == "segmentation":
            matches = retrieve(
                db,
                "encoder",
                query,
                model_only=descriptors.get("model_only", False),
                diagnostics=diagnostics,
            )
        return matches, diagnostics["graph_status"]


async def retrieve_public(descriptors):
    topic = literature.public_query(descriptors)
    searches = [literature.search_source(source, topic) for source in ("arxiv", "pubmed") if topic]
    local, *external = await asyncio.gather(
        asyncio.to_thread(lookup, descriptors), *searches, return_exceptions=True
    )
    if isinstance(local, (psycopg.Error, httpx.HTTPError, CatalogUnavailable)):
        local_status, matches, graph_status = "unavailable", [], "unavailable"
    elif isinstance(local, BaseException):
        raise local
    else:
        local_status = "ok"
        matches, graph_status = local
    return {
        **descriptors,
        "matches": matches,
        "catalog_status": local_status,
        "graph_status": graph_status,
        "literature": external,
    }


async def local_generation(evidence):
    async with httpx.AsyncClient(timeout=20) as session:
        response = await session.post(
            os.environ["OLLAMA_URL"].rstrip("/") + "/api/generate",
            json={
                "model": os.environ["OLLAMA_MODEL"],
                "stream": False,
                "format": "json",
                "system": (
                    "Use the supplied abstracts and citation scopes to suggest model comparisons for research. "
                    "Return recommendations with model_id, reason in the requested language, and paper_ids "
                    "from that candidate. A family bibliography or validation protocol does not establish "
                    "clinical performance. Omit unsupported comparisons."
                ),
                "prompt": json.dumps(evidence, ensure_ascii=False),
            },
        )
        response.raise_for_status()
        return json.loads(response.json()["response"])


generator = RunnableLambda(local_generation, name="local-generation")


async def synthesize(context):
    goal, fmt, lang = context["goal"], context["format"], context["lang"]
    matches = context["matches"]
    supported = [
        m
        for m in matches
        if any(
            ref["relation"]
            not in {
                "related-method",
                "validation-method",
                "module-bibliography",
                "documentation-family",
            }
            for ref in m["references"]
        )
    ]
    guidance = TEXT[lang]["none"]
    if supported:
        guidance = TEXT[lang][goal] + " " + TEXT[lang][fmt]
        # An optional local generator receives only retrieved public records. Resolve its
        # cited candidates against those records; references are always rendered by the server.
        if os.environ.get("OLLAMA_URL"):
            evidence = {
                "language": lang,
                "task": goal,
                "format": fmt,
                "guidance": guidance,
                "evidence": [
                    {
                        "id": i,
                        "model": m["model"],
                        "papers": [
                            {
                                "id": j,
                                "publication_id": r["id"],
                                "title": r["title"],
                                "scope": r["relation"],
                                "abstract": r["abstract"][:1800],
                            }
                            for j, r in enumerate(m["references"])
                            if r.get("abstract")
                        ][:5],
                    }
                    for i, m in enumerate(supported)
                ],
            }
            try:
                answer = await generator.ainvoke(evidence)
                ranking = []
                for suggestion in answer.get("recommendations", []):
                    i = suggestion["model_id"]
                    if type(i) is not int or not 0 <= i < len(supported):
                        continue
                    candidate = supported[i]
                    sent = {p["id"] for p in evidence["evidence"][i]["papers"]}
                    cited = {j for j in suggestion["paper_ids"] if type(j) is int and j in sent}
                    citations = [r for j, r in enumerate(candidate["references"]) if j in cited]
                    reason = suggestion["reason"]
                    if (
                        citations
                        and isinstance(reason, str)
                        and reason.strip()
                        and candidate not in ranking
                    ):
                        candidate.update(rationale=reason.strip()[:500], citations=citations)
                        ranking.append(candidate)
                # Accept the previous response format for existing Ollama deployments.
                for i in answer.get("ranked_ids", []):
                    if type(i) is int and 0 <= i < len(supported) and supported[i] not in ranking:
                        ranking.append(supported[i])
                matches = ranking + [m for m in matches if m not in ranking]
            except httpx.HTTPError, ValueError, TypeError, KeyError:
                pass
    return {
        "guidance": guidance,
        "matches": matches,
        "format": fmt,
        "goal": goal,
        "literature": context["literature"],
        "catalog_status": context["catalog_status"],
        "graph_status": context["graph_status"],
    }


retriever = RunnableLambda(retrieve_public, name="literature-retrieval")
pipeline = retriever | RunnableLambda(synthesize, name="literature-synthesis")


def response(data):
    unavailable = data["catalog_status"] == "unavailable" and not any(
        s["status"] == "ok" for s in data["literature"]
    )
    return JSONResponse(data, status_code=503 if unavailable else 200)


async def recommend(request):
    p = request.query_params
    goal, fmt, lang = p.get("goal", "segmentation"), p.get("format", "2d"), p.get("lang", "fr")
    if (
        goal not in ("classification", "segmentation", "count")
        or fmt not in ("2d", "slide", "volume")
        or lang not in TEXT
    ):
        return JSONResponse({"error": "unsupported research descriptor"}, status_code=400)
    public = p.get("public_query", "")[:160].strip()
    model = p.get("model", "")[:80].strip()
    result = await pipeline.ainvoke(
        {
            "goal": goal,
            "format": fmt,
            "lang": lang,
            "query": model or public,
            "model_only": bool(model),
            "public_query": public,
        },
        config=trace_config("literature-rag"),
    )
    return response(result)


async def search(request):
    public = request.query_params.get("public_query", "")[:160].strip()
    result = await retriever.ainvoke(
        {
            "goal": "all",
            "query": public or request.query_params.get("q", "")[:160],
            "public_query": public,
        },
        config=trace_config("literature-retrieval"),
    )
    return response(
        {k: result[k] for k in ("matches", "catalog_status", "graph_status", "literature")}
    )


app = Starlette(routes=[Route("/recommend", recommend), Route("/retrieve", search)])
