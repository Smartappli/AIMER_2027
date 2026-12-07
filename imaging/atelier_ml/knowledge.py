"""ASGI evidence service. Only public bibliography and task descriptors enter retrieval."""

import asyncio
import json
import os
import sqlite3
from pathlib import Path

import httpx
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route

from .catalog import retrieve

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


def lookup(goal, query):
    path = Path(os.environ.get("CATALOG_DB", "catalog.sqlite3")).resolve()
    db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    try:
        return retrieve(db, goal, query)
    finally:
        db.close()


async def recommend(request):
    p = request.query_params
    goal, fmt, lang = p.get("goal", "segmentation"), p.get("format", "2d"), p.get("lang", "fr")
    if (
        goal not in ("classification", "segmentation", "count")
        or fmt not in ("2d", "slide", "volume")
        or lang not in TEXT
    ):
        return JSONResponse({"error": "unsupported research descriptor"}, status_code=400)
    query = p.get("model", "")[:80].strip()
    matches = await asyncio.to_thread(lookup, goal, query)
    if query and not matches and goal == "segmentation":
        matches = await asyncio.to_thread(lookup, "encoder", query)
    supported = [
        m
        for m in matches
        if any(
            ref["relation"] not in {"related-method", "validation-method"}
            for ref in m["references"]
        )
    ]
    guidance = TEXT[lang]["none"]
    if supported:
        guidance = TEXT[lang][goal] + " " + TEXT[lang][fmt]
        # An optional local generator receives only retrieved public records. Resolve its
        # cited candidates against those records; references are always rendered by the server.
        if endpoint := os.environ.get("OLLAMA_URL"):
            prompt = json.dumps(
                {
                    "language": lang,
                    "task": goal,
                    "format": fmt,
                    "guidance": guidance,
                    "evidence": [
                        {
                            "id": i,
                            "model": m["model"],
                            "papers": [
                                {"id": j, "title": r["title"], "relation": r["relation"]}
                                for j, r in enumerate(m["references"])
                            ],
                        }
                        for i, m in enumerate(supported)
                    ],
                },
                ensure_ascii=False,
            )
            try:
                async with httpx.AsyncClient(timeout=20) as session:
                    answer = await session.post(
                        endpoint.rstrip("/") + "/api/generate",
                        json={
                            "model": os.environ["OLLAMA_MODEL"],
                            "stream": False,
                            "format": "json",
                            "system": (
                                "Suggest research comparisons in the requested language. "
                                "Use only the supplied titles, scope of each citation and protocol. "
                                "Do not infer clinical performance or invent publications. "
                                "Return JSON with a recommendations list. Each item must have "
                                "an integer model_id, a one-sentence reason, and paper_ids "
                                "from that model's evidence. Omit unsupported candidates."
                            ),
                            "prompt": prompt,
                        },
                    )
                    answer.raise_for_status()
                    ranking = []
                    for suggestion in json.loads(answer.json()["response"])["recommendations"]:
                        i = suggestion["model_id"]
                        if type(i) is not int or not 0 <= i < len(supported):
                            continue
                        item = supported[i]
                        reason = suggestion["reason"]
                        citations = [
                            item["references"][j]
                            for j in dict.fromkeys(suggestion["paper_ids"])
                            if type(j) is int and 0 <= j < len(item["references"])
                        ]
                        if (
                            item not in ranking
                            and isinstance(reason, str)
                            and reason.strip()
                            and citations
                        ):
                            item.update(rationale=reason.strip()[:500], citations=citations)
                            ranking.append(item)
                    matches = ranking + [m for m in matches if m not in ranking]
            except (httpx.HTTPError, ValueError, TypeError, KeyError):
                pass
    return JSONResponse({"guidance": guidance, "matches": matches, "format": fmt, "goal": goal})


async def search(request):
    matches = await asyncio.to_thread(lookup, "all", request.query_params.get("q", "")[:100])
    return JSONResponse({"matches": matches})


app = Starlette(routes=[Route("/recommend", recommend), Route("/retrieve", search)])
