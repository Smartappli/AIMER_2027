"""Question prompts and passage-backed shortlists for designing imaging studies."""

import re

from .descriptors import EXPECTED_ANNOTATIONS
from .evidence import verified_cards

FOCUS_FIELD = {
    "general": "annotations",
    "clinician": "population",
    "researcher": "external_validation",
    "analyst": "metrics",
}

# Question prompts also work when the optional local generator is offline.
QUESTIONS = {
    "en": {
        "segmentation": "Can pixel masks be aligned with the target on each image or slice?",
        "classification": "Is the target label available for each image, or only for the patient?",
        "count": "Can each object be identified by its own box or polygon, including touching objects?",
        "general": "Which population and imaging devices should the comparison represent?",
        "clinician": "How closely do the study population and devices reflect those in your hospital?",
        "researcher": "Which independent cohort will you reserve for external validation?",
        "analyst": "Which patient-level split, metric and operating threshold will you use on held-out data?",
    },
    "fr": {
        "segmentation": "Disposez-vous de masques alignés sur la cible dans chaque image ou coupe ?",
        "classification": "L’étiquette est-elle disponible pour chaque image ou seulement pour le patient ?",
        "count": "Chaque objet a-t-il sa propre boîte ou son propre polygone, y compris lorsque deux objets se touchent ?",
        "general": "Quelle population et quels appareils le protocole doit-il représenter ?",
        "clinician": "Dans quelle mesure la population et les appareils étudiés correspondent-ils à ceux de votre hôpital ?",
        "researcher": "Quelle cohorte indépendante réserverez-vous à la validation externe ?",
        "analyst": "Quelle séparation par patient, quelle métrique et quel seuil utiliserez-vous sur le jeu de test ?",
    },
    "nl": {
        "segmentation": "Zijn er pixelmaskers die op elk beeld of elke doorsnede met het doelgebied zijn uitgelijnd?",
        "classification": "Is er een label per beeld of alleen per patiënt?",
        "count": "Heeft elk object een eigen kader of polygoon, ook als objecten elkaar raken?",
        "general": "Welke populatie en welke beeldvormingsapparaten moet de vergelijking vertegenwoordigen?",
        "clinician": "Hoe goed komen de onderzochte populatie en apparaten overeen met die van uw ziekenhuis?",
        "researcher": "Welk onafhankelijk cohort houdt u apart voor externe validatie?",
        "analyst": "Welke splitsing per patiënt, maatstaf en beslisdrempel gebruikt u voor de testgegevens?",
    },
    "de": {
        "segmentation": "Liegen für jedes Bild oder jede Schicht pixelgenau ausgerichtete Masken des Zielgebiets vor?",
        "classification": "Gibt es eine Kennzeichnung pro Bild oder nur pro Patient?",
        "count": "Hat jedes Objekt einen eigenen Rahmen oder ein eigenes Polygon, auch wenn sich Objekte berühren?",
        "general": "Welche Population und welche Bildgebungsgeräte soll der Vergleich abdecken?",
        "clinician": "Wie gut entsprechen die untersuchte Population und die Geräte denen Ihres Krankenhauses?",
        "researcher": "Welche unabhängige Kohorte reservieren Sie für die externe Validierung?",
        "analyst": "Welche Aufteilung nach Patienten, welche Kennzahl und welchen Schwellenwert verwenden Sie für die Testdaten?",
    },
}

# These public research terms help match the reviewed populations across portal languages.
# Unrecognised topics can still use the full local hybrid and ontology search.
SUBJECTS = {
    "polyp": "polyp polyps polype polypes poliep poliepen polypen",
    "colonoscopy": "colon colonoscopy colorectal coloscopie colonoscopie koloskopie darmspiegelung colondb",
    "nuclei": "nuclei nucleus noyau noyaux celkernen zellkern zellkerne",
    "microscopy": "microscopy microscopic microscopie microscopisch mikroskopie",
    "lung": "lung pulmonary poumon pulmonaire longen lunge lungen",
    "liver": "liver hepatic foie hepatique hépatique lever leber",
    "mri": "mri irm mrt",
    "ct": "ct scanner tomodensitométrie computertomografie",
    "ultrasound": "ultrasound echographie échographie echografie ultraschall",
    "imagenet": "imagenet",
    "voc": "voc",
    "drosophila": "drosophila drosophile",
    "pediatric": "pediatric paediatric child children enfant enfants pédiatrique kinderen pédiatriques kinder pädiatrisch",
    "adult": "adult adults adulte adultes volwassenen erwachsene",
}
ALIASES = {word: term for term, words in SUBJECTS.items() for word in words.split()}


def subjects(text):
    return {ALIASES[word] for word in re.findall(r"[^\W_]+", text.casefold()) if word in ALIASES}


def shortlist(context, matches):
    goal, lang = context["goal"], context["lang"]
    audience = context.get("audience", "general")
    annotations = context.get("annotations", "unknown")
    expected = EXPECTED_ANNOTATIONS[goal]
    answer = {
        "status": "needs_annotations",
        "expected_annotations": expected,
        "focus_field": FOCUS_FIELD[audience],
        "follow_up": QUESTIONS[lang][goal if annotations != expected else audience],
        "candidates": [],
    }
    if context.get("data_status", "unprofiled") not in {"unprofiled", "ready"}:
        answer["status"] = "needs_data_review"
        answer["follow_up"] = QUESTIONS[lang][goal]
        return answer
    if annotations not in {expected, "unknown"}:
        return answer
    topic = context.get("question", "") or context.get("public_query", "")
    requested = subjects(topic)
    if topic and not requested:
        # A specific but unrecognised use case stays a bibliography search. Generic
        # architecture papers cannot establish that its population has been studied.
        answer["status"] = "insufficient_evidence"
        return answer
    for candidate in matches:
        if candidate["library"] == "smp-encoder":
            continue
        studies = []
        for card in verified_cards(candidate):
            fields = card["fields"]
            population = (
                card["title"]
                + " "
                + " ".join(fields[key].get("value", "") for key in ("annotations", "population"))
            )
            if requested <= subjects(population):
                studies.append(card)
        if studies:
            # Within a matching population prefer a study with a cited external evaluation.
            study = max(
                studies, key=lambda s: s["fields"]["external_validation"]["status"] == "reported"
            )
            answer["candidates"].append(
                {
                    "model": candidate["model"],
                    "library": candidate["library"],
                    "study": study,
                    "focus": study["fields"][FOCUS_FIELD[audience]],
                }
            )
        if len(answer["candidates"]) == 3:
            break
    if answer["candidates"]:
        answer["status"] = "provisional" if annotations == "unknown" else "candidates"
    else:
        answer["status"] = "insufficient_evidence"
    return answer
