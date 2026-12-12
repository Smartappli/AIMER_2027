"""Answer relational study questions from the published graph and reviewed study cards."""

import re
from dataclasses import dataclass
from functools import lru_cache

from langchain_core.runnables import RunnableLambda

from . import adviser, evidence, graph
from .descriptors import EXPECTED_ANNOTATIONS
from .retrieval import hydrate

# These are positive predicates. Other qualifiers (including negations, populations
# and thresholds) must still pass the ordinary subject check.
PREDICATES = {
    "external_validation": re.compile(
        r"\b(?:external validation|validation externe|externe validatie|externe[rn]? validierung)\b"
    ),
    "metrics": re.compile(
        r"\b(?:reported metrics?|metrics?|métriques?(?: rapportées?)?|metrieken|metriken|scores?)\b"
    ),
    "population": re.compile(
        r"\b(?:study population|population|studiepopulatie|studienpopulation)\b"
    ),
    "annotations": re.compile(r"\b(?:annotations?|annotaties?|annotationen)\b"),
}
NAMED_METRIC = re.compile(r"\b(?:dice|iou)\b")
STUDY_WORDS = adviser.QUESTION_WORDS | frozenset(
    "have has report reported was were est sont ont d rapporte rapportent "
    "hebben heeft rapporteert berichten hat haben ist sind".split()
)


@lru_cache(maxsize=1)
def reviewed_names():
    names = {model.casefold(): model.casefold() for _, model, _, _ in evidence.approved_cards()}
    for alias, model in (
        ("u-net", "unet"),
        ("u-net++", "unetplusplus"),
        ("unet++", "unetplusplus"),
        ("resnet-18", "resnet18"),
    ):
        if model in names:
            names[alias] = model
    alternatives = (
        "|".join(re.escape(name) for name in sorted(names, key=len, reverse=True)) or r"(?!)"
    )
    # A weight tag, longer identifier or suffix belongs to the exact variant.
    return names, re.compile(r"(?<![\w.+-])(?:" + alternatives + r")(?![\w+-]|\.\w)")


@dataclass(frozen=True)
class StudyQuery:
    subjects: frozenset[str]
    fields: tuple[str, ...]
    metrics: frozenset[str]
    models: tuple[str, ...]

    def includes_metric(self, name):
        return not self.metrics or not self.metrics.isdisjoint(
            NAMED_METRIC.findall(name.casefold())
        )

    def accepts(self, study):
        if self.models and study["model"].casefold() not in self.models:
            return False
        fields = study["fields"]
        if any(fields[key]["status"] != "reported" for key in self.fields):
            return False
        documented = {
            metric
            for cell in fields["metrics"].get("cells", [])
            for metric in NAMED_METRIC.findall(cell["name"].casefold())
        }
        return self.metrics <= documented


def plan(descriptors):
    allowed_annotations = {"unknown", EXPECTED_ANNOTATIONS[descriptors["goal"]]}
    if (
        descriptors["data_status"] not in {"unprofiled", "ready"}
        or descriptors["annotations"] not in allowed_annotations
    ):
        return None
    question = (descriptors["question"] or descriptors["public_query"]).casefold().replace("‐", "-")
    metrics = frozenset(NAMED_METRIC.findall(question))
    topic = NAMED_METRIC.sub(" ", question)
    fields = []
    for key, pattern in PREDICATES.items():
        topic, count = pattern.subn(" ", topic)
        if count or (key == "metrics" and metrics):
            fields.append(key)
    if not fields:
        return None
    disjunctions = (
        r"\b(?:or|ou|oder|of)\b" if descriptors["lang"] == "nl" else r"\b(?:or|ou|oder)\b"
    )
    if re.search(disjunctions, question):
        return None
    names, pattern = reviewed_names()
    models = tuple(dict.fromkeys(names[m[0]] for m in pattern.finditer(topic)))
    if descriptors["model_only"]:
        identifier = descriptors["query"].casefold()
        explicit = names.get(identifier, identifier)
        if models and models != (explicit,):
            return None
        models = (explicit,)
    requested = adviser.requested_subjects(
        pattern.sub(" ", topic), named_model=bool(models), question_words=STUDY_WORDS
    )
    if requested is None or not (requested or models):
        return None
    return StudyQuery(frozenset(requested), tuple(fields), metrics, models)


def named_candidates(db, goal, query, diagnostics):
    rows = db.execute(
        """SELECT m.id FROM unnest(%s::text[]) WITH ORDINALITY AS q(name, position)
        JOIN kb.model m ON lower(m.model)=q.name WHERE m.goal=%s ORDER BY q.position,m.id""",
        (list(query.models), goal),
    ).fetchall()
    paths = {}
    if rows and query.subjects:
        paths, diagnostics["graph_status"] = graph.paths(db, " ".join(sorted(query.subjects)))
    return hydrate(db, [row[0] for row in rows], paths, [])


def answer(context):
    study_query = context["study_query"]
    advice = adviser.shortlist(context, context["matches"], study_query=study_query)
    paths = {
        (model["library"], model["model"], ref["id"]): path
        for model in context["matches"]
        for ref in model["references"]
        if (path := ref.get("concept_path")) and path.get("publication") == ref["id"]
    }
    for candidate in advice["candidates"]:
        key = (candidate["library"], candidate["model"], candidate["study"]["publication_id"])
        if key in paths:
            candidate["concept_path"] = paths[key]
    return advice | {"required_fields": study_query.fields}


agent = RunnableLambda(answer, name="kag-agent")
