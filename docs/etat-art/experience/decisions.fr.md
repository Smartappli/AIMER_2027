# Quand deux règles de diffusion prennent des décisions différentes

## Protocole et unité d’observation

Ce supplément porte sur le banc de décision de la révision `122df0dcea942350c85af94b49abab5c3ad9dec9`. Un tour comprend trois modèles candidats locaux et un agrégat. Les trois établissements fictifs examinent les mêmes quatre candidats avec les deux règles. Le fichier `observations.csv` contient les effectifs annotés, les normes de mise à jour et les comptages des validations locales. Un fichier séparé, `adjudication.csv`, conserve les sites que le générateur a désignés comme affectés. Cette assignation précède la simulation des observations. Aucune expertise clinique n’a déterminé ces étiquettes. [Jeu fixe et générateur](https://github.com/Smartappli/AIMER_2027/tree/122df0dcea942350c85af94b49abab5c3ad9dec9/imaging/benchmarks/poisoning_cohort)

Les limites individuelles d’exclusion sont identiques dans les profils V2 et V3. V2 ajoute une quarantaine lorsqu’au moins deux sites signalent, pour le même candidat, une baisse du Dice supérieure à la moitié de leur limite individuelle. V3 exige une baisse supérieure aux deux tiers de cette limite chez deux sites, ou supérieure au tiers chez les trois. Ces critères peuvent conduire à des désaccords dans les deux sens. La règle est appliquée avant la lecture des étiquettes. Un incident compte comme détecté si l’agrégat ou au moins un candidat local affecté est mis en quarantaine. Une quarantaine touchant uniquement un candidat non affecté laisse l’incident dans les événements manqués. Pour un tour propre, toute quarantaine compte comme fausse alerte. L’unité comptée est le tour, même quand plusieurs candidats déclenchent une alerte. [Calcul des décisions et des issues](https://github.com/Smartappli/AIMER_2027/blob/122df0dcea942350c85af94b49abab5c3ad9dec9/imaging/benchmarks/poisoning.py) · [Votes par candidat](https://github.com/Smartappli/AIMER_2027/blob/122df0dcea942350c85af94b49abab5c3ad9dec9/imaging/workshop_ml/review_evidence.py)

## Résultats appariés

Le jeu historique de 96 tours et les 20 panels générés avec les graines 937100 à 937119 sont présentés séparément. Chaque panel comporte 48 tours incidents et 48 tours propres par construction. « Positif » désigne la détection selon la définition précédente dans un tour incident, et une fausse alerte dans un tour propre. Les quatre colonnes centrales comptent des tours distincts.

| Échantillon et issue | Positif avec les deux | V2 seule | V3 seule | Aucun positif | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Jeu historique, incident | 36 | 0 | 1 | 11 | 48 |
| Jeu historique, propre | 6 | 2 | 0 | 40 | 48 |
| 20 panels, incident | 676 | 43 | 24 | 217 | 960 |
| 20 panels, propre | 64 | 54 | 20 | 822 | 960 |

Passer de V2 à V3 écarte 43 détections et en ajoute 24. Le solde de 19 masque donc 67 tours incidents discordants. Parmi ces 67 tours, 42 des 43 détectés avec V2 seule et les 24 détectés avec V3 seule portent l’étiquette « subtil ». Dans les tours propres, 54 fausses alertes disparaissent et 20 apparaissent. Le jeu historique seul aurait suggéré un gain d’une détection et deux fausses alertes de moins. L’inversion du solde de détection donne une raison concrète de publier les résultats par panel. [Protocole des réplications](https://github.com/Smartappli/AIMER_2027/blob/122df0dcea942350c85af94b49abab5c3ad9dec9/docs/benchmark.md#twenty-paired-replications)

## Quelle importance accorder à un incident manqué ?

Soit π la fraction hypothétique des tours incidents dans le contexte où l’on envisage la règle. Soient H la perte attribuée à un incident manqué et Q la perte attribuée à une quarantaine injustifiée dans un tour propre. Ces deux coûts sont supposés constants, strictement positifs et exprimés dans la même unité. En appliquant les fréquences conditionnelles des 20 panels, la différence de coût attendu par tour, V2 moins V3, est **[34(1 − π)Q − 19πH]/960**. La valeur de H/Q qui égalise les coûts est de 1,79 pour π = 50 %, de 16,11 pour π = 10 % et de 177,16 pour π = 1 %. Au-dessus de ce rapport, V2 donne la perte attendue la plus faible dans ce calcul.

Le rapport change si les coûts dépendent du site, de la gravité de l’incident ou du délai avant la prochaine mise à jour. La variation de π suppose aussi que, dans chaque catégorie, les taux conditionnels de détection et de fausse alerte restent ceux du générateur. Un parc de scanners différent ou une évolution des pratiques d’annotation peut les modifier. L’atelier ne mesure ici ni fréquence réelle d’incidents, ni délais de revue, ni préjudices pour les patients. Les chiffres posent une question à instruire localement avant un déploiement. Vickers et Elkin ont exposé le rôle des conséquences relatives des erreurs dans l’évaluation de décisions cliniques. Ici, le calcul porte sur deux règles binaires de diffusion et sur des coûts hypothétiques par tour. [Vickers et Elkin, *Medical Decision Making*, 2006](https://doi.org/10.1177/0272989X06295361)

## Rejouer les comptages

Le [rapport JSON](paired-release.json) conserve les effectifs par graine et les empreintes des fichiers d’entrée du panel historique. Depuis la racine du dépôt contenant ce supplément, les commandes suivantes exécutent l’analyse sur la révision de référence dans un second répertoire. La commande finale compare le résultat au rapport archivé. Le programme applique les règles aux mesures avant d’associer les étiquettes. Ses tests vérifient les comptages et le seuil de coût à 10 % par arithmétique rationnelle.

```sh
supplement="$PWD/docs/etat-art/experience/decisions.fr.md"
archive="$PWD/docs/etat-art/experience/paired-release.json"
git worktree add --detach ../aimer-replay-122df0d 122df0dcea942350c85af94b49abab5c3ad9dec9
cd ../aimer-replay-122df0d/imaging
sed -n '/^```python$/,/^```$/p' "$supplement" | sed '1d;$d' | uv run --locked python - /tmp/paired-release.json
cmp /tmp/paired-release.json "$archive"
```

```python
import hashlib
import json
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from benchmarks.poisoning import COHORT, adjudication, replay
from benchmarks.poisoning_cohort.generate import generate

profiles = [
    json.loads((COHORT / name).read_text(encoding="utf-8"))["sites"]
    for name in ("policy-corroborated.json", "policy-concordance.json")
]


def tally(directory):
    v2, v3 = (replay(directory, profile) for profile in profiles)
    labels = adjudication(directory, v2)
    counts = Counter()
    for round_id, (affected, subtle, *_) in labels.items():
        sites = ("aggregate", *affected) if affected else tuple(v2[round_id])
        a, b = (any(run[round_id][site] for site in sites) for run in (v2, v3))
        counts[bool(affected), a, b] += 1
        if subtle:
            counts["subtle", a, b] += 1
    return counts


def row(counts, group):
    return tuple(counts[group, a, b] for a, b in ((1, 1), (1, 0), (0, 1), (0, 0)))


historical = tally(COHORT)
assert row(historical, True) == (36, 0, 1, 11)
assert row(historical, False) == (6, 2, 0, 40)
pooled = Counter()
panels = []


def report(counts):
    return {
        group: row(counts, key)
        for group, key in (("incident", True), ("clean", False), ("subtle_incident", "subtle"))
    }


with TemporaryDirectory() as tmp:
    for seed in range(937100, 937120):
        generate(Path(tmp), seed=seed)
        counts = tally(Path(tmp))
        pooled.update(counts)
        panels.append({"seed": seed, "counts": report(counts)})
assert row(pooled, True) == (676, 43, 24, 217)
assert row(pooled, False) == (64, 54, 20, 822)
assert row(pooled, "subtle") == (441, 42, 24, 213)
pi = Fraction(1, 10)
threshold = (54 - 20) * (1 - pi) / ((43 - 24) * pi)
assert threshold == Fraction(306, 19)

inputs = ("observations.csv", "adjudication.csv", "policy-corroborated.json", "policy-concordance.json")
data = {
    "revision": "122df0dcea942350c85af94b49abab5c3ad9dec9",
    "unit": "synthetic three-site round with four candidates",
    "columns": ["both_positive", "v2_only", "v3_only", "neither_positive"],
    "definitions": {
        "incident": "Positive if the aggregate or a local candidate of an affected site was quarantined.",
        "clean": "Positive if any of the four candidates was quarantined.",
        "subtle_incident": "Generator-labelled subset of incident rounds.",
    },
    "normalized_input_sha256": {
        name: hashlib.sha256((COHORT / name).read_text(encoding="utf-8").encode()).hexdigest()
        for name in inputs
    },
    "historical": {"seed": 20270411, "counts": report(historical)},
    "replications": panels,
    "pooled_replications": report(pooled),
}
Path(sys.argv[1]).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
```
