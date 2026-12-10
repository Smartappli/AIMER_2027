"""Question prompts and passage-backed shortlists for designing imaging studies."""

import re

from .descriptors import EXPECTED_ANNOTATIONS, has_math_symbol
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
    "colonoscopy": (
        "colon colonoscopy colorectal colorectaux colorectale kolorektale coloscopie colonoscopie "
        "koloskopie koloskopiebildern darmspiegelung colondb"
    ),
    "nuclei": "nuclei nucleus noyau noyaux celkern celkernen zellkern zellkerne zellkernen",
    "membrane": "membrane membranes membraan membranen membran",
    "electron": "electron électronique electronen elektronen",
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

# Only these words may be omitted when testing a question against a reviewed study.
# Keep anatomy, acquisition details, demographics, negations and cohort names out
# of this list: omitting one could turn a related paper into an unsupported claim.
QUESTION_WORDS = frozenset(
    """
    a an and are as at by can could compare comparison do for from how i in is model models of on
    or our should the them to use using what which with would you recommend recommended
    image images imaging segmentation segment segmenting classify classification count counting
    à au aux avec comparer comparaison de des du en et la le les l ma mon notre ou par pour
    quel quels quelle quelles pourraient sur un une utiliser recommander modèle modèles imagerie segmenter
    compter classer classification comptage dénombrement
    aan als bij dat de een en het in met mijn model modellen of om ons op te van voor welk welke
    vergelijken gebruiken aanbevelen beelden afbeeldingen beeldvorming segmentatie segmenteren tellen classificeren zouden kunnen
    am auf aus bei das dem den der des die ein eine einer eines für im in ist mit modell modelle
    oder um und von zu welche welches welchen könnten vergleichen empfehlen verwenden bild bilder bildern
    bildgebung segmentierung segmentieren klassifikation klassifizieren zählen zählung
    """.split()
)
# A modality or population alone does not identify what is being segmented or
# classified. ImageNet and VOC name the specific supervised benchmarks on the cards.
TARGETS = {"polyp", "nuclei", "membrane", "lung", "liver", "imagenet", "voc"}
SUBJECT_PHRASES = {
    "cell nuclei": "nuclei",
    "cell nucleus": "nuclei",
    "noyaux cellulaires": "nuclei",
    "noyau cellulaire": "nuclei",
    "cell membranes": "membrane",
    "cell membrane": "membrane",
    "membranes cellulaires": "membrane",
    "membrane cellulaire": "membrane",
    "imagenet 2012": "imagenet",
    "pascal voc 2007": "voc",
    "pascal voc": "voc",
}
PHRASE_PATTERN = re.compile(r"\b(?:" + "|".join(map(re.escape, SUBJECT_PHRASES)) + r")\b")


def subjects(text):
    return {ALIASES[word] for word in re.findall(r"[^\W_]+", text.casefold()) if word in ALIASES}


def requested_subjects(topic, *, named_model=False, question_words=QUESTION_WORDS):
    if not topic:
        return set()  # An explicit model lookup may show its reviewed benchmark studies.
    # Tokenizing an inequality would discard the relation the study must establish.
    if has_math_symbol(topic):
        return None
    normalized = PHRASE_PATTERN.sub(lambda m: SUBJECT_PHRASES[m[0]], topic.casefold())
    words = re.findall(r"[^\W_]+", normalized)
    if any(word not in ALIASES and word not in question_words for word in words):
        return None
    requested = subjects(normalized)
    return requested if named_model or requested & TARGETS else None


def shortlist(context, matches, *, study_query=None):
    goal, lang = context["goal"], context["lang"]
    audience = context.get("audience", "general")
    annotations = context.get("annotations", "unknown")
    expected = EXPECTED_ANNOTATIONS[goal]
    focus = study_query.fields[0] if study_query else FOCUS_FIELD[audience]
    answer = {
        "status": "needs_annotations",
        "expected_annotations": expected,
        "focus_field": focus,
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
    requested = study_query.subjects if study_query else requested_subjects(topic)
    if requested is None:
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
            if requested <= subjects(population) and (not study_query or study_query.accepts(card)):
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
                    "focus": study["fields"][focus],
                }
            )
        if len(answer["candidates"]) == 3:
            break
    if answer["candidates"]:
        answer["status"] = "provisional" if annotations == "unknown" else "candidates"
    else:
        answer["status"] = "insufficient_evidence"
    return answer
