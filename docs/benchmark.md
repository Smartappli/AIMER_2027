# Benchmark longitudinal de comptage

Le benchmark répond à deux questions. Une modification change-t-elle les objets retrouvés sur les mêmes images ? Combien de temps prend le même lot sur un poste comparable ?

## Rejouer la référence publique

```sh
cd imaging
uv sync --locked --extra syft --python 3.12
uv run --locked --extra syft python -m benchmarks.count --baseline benchmarks/reference.json
```

Les huit champs du jeu d’essai contiennent 18 formes annotées de deux classes. Ils incluent un champ vide, des objets adjacents et des objets dans des tuiles chevauchantes. Le petit détecteur Ultralytics a été entraîné sur d’autres formes géométriques. Les données, la géométrie des annotations, l’architecture, les poids figés au format safetensors et la référence mesurée sont versionnés. Le banc exécute la chaîne de comptage de l’atelier sur CPU, avec un échauffement, puis cinq passages par défaut. `--repeats` et `--threads` règlent la mesure.

| Indicateur | Définition |
| --- | --- |
| MAE | Moyenne des erreurs absolues entre total prédit et total annoté par champ. |
| MAE par classe et macro-MAE | Erreur par classe sur tous les champs, puis moyenne entre classes. |
| Biais par classe | Moyenne signée des comptes prédits moins les comptes de référence. |
| Précision, rappel, FP, FN | Appariement de même classe un-à-un par confiance décroissante avec IoU de boîte ≥ 0,5. |
| Durée médiane et p95 | Temps du lot complet incluant lecture, inférence, déduplication et écriture du résultat. Le chargement initial et l’échauffement précèdent la mesure. |

La référence versionnée donne 18 objets retrouvés et un faux positif, soit une MAE de **0,125 objet par champ** sur ce jeu synthétique. Un total exact peut cacher un objet manqué et une détection erronée. Les rapports conservent donc les deux types d’erreur. Les seuils de la CI concernent ce protocole de régression logicielle. La performance médicale doit être mesurée séparément sur la population et les images du protocole.

## Lire l’historique

Chaque push et pull request déclenche le workflow **Imagerie**. La CI récupère un historique réussi de la branche de référence, ajoute la mesure du commit testé et archive `benchmark-comptage` pendant 90 jours. Les nouveaux artefacts reprennent les points plus anciens. Après une période sans artefact disponible, le suivi repart de la référence versionnée. La synthèse apparaît dans GitHub Actions.

| Fichier dans `reports/benchmark/` | Contenu |
| --- | --- |
| `run.json` | Qualité par classe, durées brutes, versions, processeur, threads, commit, date UTC, empreintes des données et des poids. |
| `comparison.json` | Comparaison au précédent commit comparable et à la référence figée. |
| `history.json` | Série des points déjà collectés, dédupliqués par commit et protocole. |
| `summary.md` | Tableau lisible du résultat courant et des régressions. |

Pour maintenir un historique local :

```sh
uv run --locked --extra syft python -m benchmarks.count --history reports/benchmark/history.json --baseline benchmarks/reference.json
```

Les variations de qualité sont comparées à données, poids, résolution, couverture des tuiles et seuils identiques. Une hausse de MAE supérieure à 0,125 ou une baisse de précision ou de rappel supérieure à 0,03 fait échouer le contrôle. Une modification de référence nécessite une régénération explicite et une revue du protocole. Les variations temporelles sont présentées lorsque la machine, le système et le nombre de threads sont comparables. Sur des runners partagés, l’ordonnancement peut affecter les temps.

## Évaluer un jeu privé sur site

Préparez les annotations indépendamment de l’inférence. Dans le manifeste JSON, listez les classes dans l’ordre du checkpoint et les boîtes de chaque plan, dans le repère original, avec borne droite et borne basse exclusives. Une image 2D a un plan. Chaque boîte contient `[classe, gauche, haut, droite, bas]`.

```json
{
  "classes": ["cellule", "marqueur"],
  "cases": [
    {"image": "champ.png", "planes": [[[0, 12, 14, 30, 32], [1, 50, 42, 64, 56]]]}
  ]
}
```

```sh
uv run --locked --extra syft python -m benchmarks.count --weights /site/count.pt --manifest /site/evaluation/manifest.json --tile 640 --overlap 128 --output /site/rapports/comptage
```

Conservez les rapports privés sur le site. Pour comparer une nouvelle série, réutilisez `run.json` comme `--baseline` avec le même protocole. Pour comparer des poids différents, consultez les résultats des deux protocoles sur le même lot et documentez le changement d’empreinte. Une séparation par patient et par établissement permet d’examiner l’effet du changement d’hôpital. [Metrics Reloaded](https://doi.org/10.1038/s41592-023-02151-z)

## Recréer les poids synthétiques

Depuis `imaging/`, exécutez `uv run --locked --extra syft python benchmarks/train_fixture.py`. Le script utilise la graine 274, génère 96 champs d’entraînement et 24 champs de validation puis apprend un petit détecteur pendant 80 époques. Il réécrit uniquement le fichier de poids synthétiques dans `benchmarks/`. Une révision des poids ouvre une nouvelle série de mesure.
