"""Validate research descriptors before retrieval or storage. Shared by both ASGI services."""

import re
import unicodedata

GOALS = {"segmentation", "classification", "count"}
FORMATS = {"2d", "slide", "volume"}
EXPECTED_ANNOTATIONS = {
    "segmentation": "masks",
    "classification": "image_labels",
    "count": "instances",
}
PROFILE_STATES = {"unprofiled", "ready", "partial", "missing", "mask_grid", "mixed_format"}
LANGUAGES = {"en", "fr", "nl", "de"}
AUDIENCES = {
    "general": "Study team",
    "clinician": "Physician",
    "researcher": "Researcher",
    "analyst": "Data analyst",
}
ANNOTATIONS = {
    "unknown": "To be specified",
    "masks": "Pixel masks",
    "image_labels": "One label per image",
    "instances": "Boxes or polygons per object",
    "points": "One point per object",
    "counts": "Total count per image",
    "none": "Unlabelled images",
}
SENSITIVE = re.compile(
    r"@|://|www\.|[<>\\{}]|\b(?:mrn|niss|insz|iban|dob|patient\s*(?:id|number|name)|"
    r"numéro national|date de naissance|rijksregisternummer|geboortedatum|geburtsdatum|"
    r"patientennummer|patiëntnummer|api[_ -]?key|bearer)\b|\b\d{1,4}[-/.]\d{1,2}[-/.]\d{2,4}\b|"
    r"\b\d{2}[. -]\d{2}[. -]\d{2}[- .]\d{3}[- .]\d{2}\b|\+\d[\d ()-]{7,}\d|"
    r"\b(?:ignore|override|ignorez|negeer|ignoriere)\b.{0,30}\b"
    r"(?:instructions?|previous|system|précédentes|instructies|anweisungen)\b",
    re.I,
)


def has_math_symbol(text):
    return any(unicodedata.category(char) == "Sm" for char in text)


def safe_text(value, size):
    if not isinstance(value, str) or len(value) > size:
        return False
    normalized = unicodedata.normalize("NFKC", value)
    return (
        len(normalized) <= size
        and not any(unicodedata.category(c) in {"Cc", "Cf", "Cs"} for c in value)
        and not SENSITIVE.search(normalized)
    )


def descriptors(params, *, search=False):
    keys = (
        {"q", "public_query"}
        if search
        else {
            "goal",
            "format",
            "lang",
            "model",
            "public_query",
            "q",
            "audience",
            "annotations",
            "data_status",
            "literature_scope",
        }
    )
    if not isinstance(params, dict) or set(params) - keys:
        raise ValueError("Invalid research descriptor")
    data = {}
    for key, value in params.items():
        if not safe_text(value, 80 if key == "model" else 160):
            raise ValueError("Invalid research descriptor")
        data[key] = unicodedata.normalize("NFKC", value).strip()
    topic = data.get("public_query", "")
    goal = "all" if search else data.get("goal", "segmentation")
    fmt, lang = data.get("format", "2d"), data.get("lang", "fr")
    audience, annotations = data.get("audience", "general"), data.get("annotations", "unknown")
    data_status = data.get("data_status", "unprofiled")
    literature_scope = data.get("literature_scope", "public")
    if (
        (not search and goal not in GOALS)
        or fmt not in FORMATS
        or lang not in LANGUAGES
        or audience not in AUDIENCES
        or annotations not in ANNOTATIONS
        or data_status not in PROFILE_STATES
        or literature_scope not in {"public", "local"}
    ):
        raise ValueError("Invalid research descriptor")
    if data.get("model") and not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._+\-]*", data["model"]):
        raise ValueError("Invalid model identifier")
    if topic and re.search(r"(?<!\d)\d{7,}(?!\d)", topic):
        raise ValueError("Use public keywords")
    question = data.get("q", "")
    query = data.get("model") or question or topic
    return {
        "goal": goal,
        "format": fmt,
        "lang": lang,
        "query": query,
        "model_only": bool(data.get("model")),
        "public_query": topic,
        "question": question,
        "audience": audience,
        "annotations": annotations,
        "data_status": data_status,
        "literature_scope": literature_scope,
    }
