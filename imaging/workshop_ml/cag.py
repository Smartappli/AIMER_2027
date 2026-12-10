"""Use Ollama's resident prompt prefix for the versioned public methods guide."""

import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

from langchain_core.runnables import RunnableLambda

from . import ollama
from .descriptors import has_math_symbol

GUIDE = Path(__file__).resolve().parents[1] / "evidence" / "method-guide.json"
METRICS = {
    "dice": "dice",
    "iou": "iou",
    "jaccard": "iou",
    "precision": "precision",
    "précision": "precision",
    "precisie": "precision",
    "präzision": "precision",
    "recall": "recall",
    "rappel": "recall",
    "sensibilité": "recall",
    "sensitivity": "recall",
    "sensitiviteit": "recall",
    "sensitivität": "recall",
}
REQUESTS = {
    "compare": (
        "compare",
        "what is the difference between",
        "comparer",
        "comparez",
        "quelle est la différence entre",
        "vergelijk",
        "wat is het verschil tussen",
        "vergleiche",
        "was ist der unterschied zwischen",
    ),
    "define": (
        "define",
        "what is",
        "what are",
        "how do you calculate",
        "explain",
        "définir",
        "expliquer",
        "qu est ce que",
        "comment calculer",
        "comment interpréter",
        "que mesure",
        "wat is",
        "wat zijn",
        "hoe bereken je",
        "was ist",
        "was sind",
        "wie berechnet man",
    ),
}
CONNECTORS = frozenset(
    "a an the and coefficient coefficients index indices score scores for masks "
    "l le la les et de du des d indice indices coefficient coefficients "
    "de het en van coëfficiënt und der die das den dem von koeffizient index".split()
)


def plan(descriptors):
    if (
        descriptors["model_only"]
        or descriptors["public_query"]
        or descriptors["data_status"] != "unprofiled"
        or has_math_symbol(descriptors["question"])
    ):
        return None
    question = " ".join(re.findall(r"[^\W_]+", descriptors["question"].casefold()))
    for intent, prefixes in REQUESTS.items():
        for prefix in prefixes:
            if not question.startswith(prefix + " "):
                continue
            words = question[len(prefix) + 1 :].split()
            if any(word not in CONNECTORS and word not in METRICS for word in words):
                return None
            topics = list(dict.fromkeys(METRICS[word] for word in words if word in METRICS))
            if topics and (intent != "compare" or len(topics) > 1):
                # Only canonical public terms enter the generator, including on a cache miss.
                return {"intent": intent, "topics": topics, "lang": descriptors["lang"]}
    return None


@lru_cache(maxsize=1)
def compile_guide(raw):
    guide = json.loads(raw)
    edition = hashlib.sha256(raw).hexdigest()
    sections = {key: entry["en"] for key, entry in guide["passages"].items()}
    # The edition comes first. Ollama can reuse this prefix only for compatible
    # tokens on the same loaded model. Eviction simply makes the next request cold.
    prefix = (
        f"Public workshop methods guide {edition}. Select the passages that answer the request. "
        "For definitions include each requested definition. For comparisons use the relation when available. "
        'Return JSON of the form {"passages": ["passage_id"]}.\n'
        + json.dumps(sections, sort_keys=True)
    )
    return guide, edition, prefix


async def answer(request):
    guide, edition, prefix = compile_guide(GUIDE.read_bytes())
    topics = set(request["topics"])
    passages = {
        key: entry for key, entry in guide["passages"].items() if set(entry["topics"]) <= topics
    }
    selection, cached_tokens = await ollama.generate(
        {
            "system": prefix,
            "prompt": json.dumps({"intent": request["intent"], "topics": request["topics"]}),
            "format": {
                "type": "object",
                "properties": {
                    "passages": {
                        "type": "array",
                        "items": {"type": "string", "enum": list(passages)},
                        "minItems": 1,
                        "maxItems": len(passages),
                    }
                },
                "required": ["passages"],
                "additionalProperties": False,
            },
            "options": {"temperature": 0, "num_predict": 96},
            "keep_alive": "5m",
        },
        # Allow a cold model load while leaving time for retrieval within the portal's 45s limit.
        read_timeout=25,
    )
    ids = selection.get("passages") if isinstance(selection, dict) else None
    if not isinstance(ids, list) or not 1 <= len(ids) <= len(passages):
        return None
    covered = set()
    selected = []
    for key in ids:
        if not isinstance(key, str) or key not in passages or key in selected:
            return None
        selected.append(key)
        covered.update(passages[key]["topics"])
    if covered != topics or (request["intent"] == "define" and not topics.issubset(selected)):
        return None
    guide_result = {
        **guide["source"],
        "edition": edition,
        "cached_tokens": cached_tokens,
        "passages": [{"id": key, "text": passages[key][request["lang"]]} for key in selected],
    }
    return {
        "route": "cag",
        "guide": guide_result,
        "guidance": " ".join(p["text"] for p in guide_result["passages"]),
        "goal": request["goal"],
        "format": request["format"],
        "advice": None,
        "matches": [],
        "article_passages": [],
        "literature": [],
        "catalog_status": "not_requested",
        "graph_status": "not_requested",
        "vector_status": "not_requested",
        "generation_status": "applied",
    }


agent = RunnableLambda(answer, name="cag-agent")
