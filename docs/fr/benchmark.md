<a id="longitudinal-imaging-benchmarks"></a>

# Points de référence pour l'imagerie longitudinale

[English](../benchmark.md) · **Français** · [Nederlands](../nl/benchmark.md) · [Deutsch](../de/benchmark.md)

Pour la bibliothèque d'articles, le PDF repère d'extraction compare la récupération des données publiées à partir de pages natives et numérisées [Évaluation PDFium et Docling](pdf-extraction.md).

Le flux de travail d'imagerie mesure trois prédictions différentes sur les données synthétiques. La segmentation prédit un masque de premier plan, la classification attribue une étiquette à l'ensemble d'une image et le comptage localise les objets individuels. Tous les trois fonctionnent sur CPU avec les dépendances d'imagerie verrouillées et travaillent hors ligne. L'expérience de classification s'effectue à partir de la ligne de commande et CI. Le portail propose des modèles de classification dans son catalogue scientifique [Architecture des ateliers](architecture.md#from-an-image-to-a-result).

<a id="segmentation-and-classification"></a>

## Segmentation et classement

```sh
cd imaging
uv sync --locked --python 3.15.2
uv run --locked python -m benchmarks.vision --baseline benchmarks/vision_reference.json
```

Chaque train sur 24 a généré des champs et évalue 18 des champs séparés, six pour le fond vide, une cellule et un marqueur. Des graines séparées génèrent les deux ensembles. Les masques proviennent des annotations de forme. Les deux tâches utilisent le prétraitement Albumentations image/mask de l'atelier. Le référentiel de segmentation forme l'U-Net SMP de l'atelier avec un timm encodeur ResNet18. Le classificateur d'image entière forme un timm ResNet18 avec une normalisation de groupe et trois sorties. Les deux commencent à partir de poids ensemencés, lancent cinq époques sur un filet CPU et utilisent les champs retenus uniquement pour l'évaluation.

| Ce que le score capture | Référence synthétique surgelée | Porte contre la référence et le précédent commit comparable |
| --- | ---: | --- |
| Moyenne des dés avant-plan / IoU sur les masques de référence non vides | 0.9494 / 0.9040 | Baisse maximale absolue de 0.04 / 0.05 |
| Fraction d'images de référence vides avec n'importe quel premier plan prévu | 0 / 6 | Toute augmentation échoue |
| Précision de l'image entière / précision équilibrée / macro-F1 | 1.0 / 1.0 / 1.0 | Baisse maximale absolue de 0.04 pour chaque |

Moyennes de précision équilibrées par catégorie de rappel. Macro-F1 donne à chaque classe un poids égal et pénalise une classe non prédictive. La matrice de confusion énumère les classes réelles par rangée et les classes prévues par colonne dans l'ordre `empty`, `cell`, `marker`. Ces petites tâches synthétiques rendent les changements logiciels mesurables. Évaluer séparément le rendement médical d'une population cible indépendante.

L'artefact d'action `benchmark-segmentation-classification` contient `run.json`, `comparison.json`, `history.json` et `summary.md` de `reports/segmentation-classification/`. Il enregistre le commit, les versions logicielles, le matériel, les empreintes digitales fractionnées et la recette de formation. Les délais couvrent l'inférence complète après échauffement, avec des échantillons médians, p95 et individuels. Comparer les chronométrages sur le matériel correspondant. Une autre empreinte digitale ou recette d'évaluation nécessite une référence revue. Pass `--history path/to/history.json` pour reproduire une comparaison longitudinale. [Référence surgelée](../../imaging/benchmarks/vision_reference.json)

<a id="compare-training-augmentation-and-explain-a-prediction"></a>

### Comparer l'augmentation de la formation et expliquer une prédiction

Exécutez les deux commandes à partir de `imaging/` sur le même commit. Le premier est le contrôle. La deuxième utilise une référence en version séparée et écrit ses résultats sous `augmentation/`.

```sh
uv run --locked python -m benchmarks.vision --baseline benchmarks/vision_reference.json --explain-case 1
uv run --locked python -m benchmarks.vision --augmentation --control reports/segmentation-classification/run.json --baseline benchmarks/augmentation_reference.json --explain-case 1
```

Le traitement applique une vue d'entraînement ensemencée par champ à l'aide d'une traduction allant jusqu'à 8% plus des changements de luminosité et de contraste optionnels. L'image et son masque partagent la même transformation spatiale. Les masques utilisent l'interpolation du voisinage le plus proche. Les cas originaux, les images cachées, les étiquettes de classe, l'initialisation et le nombre d'époques sont identiques entre les bras. CI conserve à la fois les antécédents et le changement apparié des scores de qualité. Sur la référence synthétique, Dice passe de 0.9494 à 0.9510 et IoU de 0.9040 à 0.9067. Les deux classificateurs étiquetés 18 de 18 champs correctement. La performance d'une population de patients nécessite une évaluation séparée avec des transformations cliniquement appropriées [Référence augmentée](../../imaging/benchmarks/augmentation_reference.json) · [La formation se transforme](../../imaging/workshop_ml/training.py)

Chaque `run.json` comprend la précision, la sensibilité et la spécificité des pixels communs, ainsi que la précision, la sensibilité, la spécificité, la F1 et le support de chaque classe de classificateur. La précision est enregistrée comme zéro lorsqu'une classe n'a pas de prédictions. La spécificité par classe utilise toutes les autres classes comme négatifs. Inspectez la matrice de confusion à côté de ces scores. Le temps de traitement médian chaud donne un débit dans les champs par seconde. CPU RAM et les mesures du système de fichiers temporaires sont enregistrées en même temps que la qualité du modèle. [Définitions des ressources](observabilite.md#worker-resources-and-network-traffic)

`--explain-case 1` sélectionne le deuxième champ retenu. Le répertoire `class-explanation/` contient le champ, sa carte d'occlusion et les changements de probabilité mesurés pour la classe originale prédite [Comment interpréter l'explication](model-validation.md#explain-a-case-locally).

<a id="reproduce-the-public-baseline"></a>

## Reproduisez le niveau de référence public

```sh
cd imaging
uv sync --locked --python 3.15.2
uv run --locked python -m benchmarks.count --baseline benchmarks/reference.json
```

Huit champs contiennent 18 des formes annotées en deux classes, y compris un champ vide, des objets adjacents et des tuiles recoupantes. Un petit détecteur Ultralytics a été formé sur des images synthétiques séparées. Les accessoires, annotations, architecture, poids congelés safetensors et base de référence sont en version. La course CPU utilise un échauffement suivi de cinq passes mesurées par défaut. Changement `--repeats` et `--threads` selon les besoins.

| Métrique | Définition |
| --- | --- |
| MAE | Différence absolue moyenne entre les nombres prévus et annotés par champ |
| Par classe MAE et macroMAE | Erreur pour chaque classe à travers les champs, puis la moyenne à travers les classes |
| RMSE et taux de comptage exact | Erreur de nombre carré moyen racine et fraction de champs avec un total exactement correct, y compris les champs vides |
| Préjugé par classe | Différence moyenne signée entre les nombres prévus et de référence |
| Précision, rappel FP et FN | Correspondance de même classe en ordre de confiance décroissant avec la boîte IoU d'au moins 0.5 |
| Médiane et latence p95 | Temps complet de lecture, d'inférence, de dédoublement et de sortie après le chargement et l'échauffement du modèle |

La version de référence de comptage a trouvé tous les 18 objets et un faux positif. Sept des huit champs ont le nombre exact, le MAE est **0.125 objets par champ** et le RMSE est **0.354**. Des dénombrements totaux corrects peuvent cacher un objet manqué et un faux positif, donc inspectez les deux. [Référence de comptage surgelée](../../imaging/benchmarks/reference.json)

<a id="read-the-history"></a>

## Lire l'histoire

Le flux de travail d'imagerie s'exécute sur les requêtes poussées et tirées. Il importe les plus récents antécédents de branches de base, ajoute le commit testé et conserve l'artefact `benchmark-comptage` pendant 90 jours. Chaque nouvel artefact porte des points précédents en avant. Si les artefacts précédents ont expiré, la référence en version fournit le niveau de référence.

| Fichier sous `reports/benchmark/` | Table des matières |
| --- | --- |
| `run.json` | Résultats par classe, timings bruts, versions, CPU, threads, commit, UTC time et data/weight hashes |
| `comparison.json` | Changements par rapport à un engagement antérieur comparable et au niveau de référence gelé |
| `history.json` | Points historiques dupliqués par commit et protocole |
| `summary.md` | Résultats et régressions lisibles par l'homme |

```sh
uv run --locked python -m benchmarks.count --history reports/benchmark/history.json --baseline benchmarks/reference.json
```

Les comparaisons de qualité exigent des images, des poids, une résolution identiques, un chevauchement des tuiles et des seuils. Une augmentation MAE ou RMSE supérieure à 0.125, une diminution exacte du taux de comptage supérieure à 0.125, ou une diminution de précision ou de rappel supérieure à 0.03 échoue la porte. Les entrées antérieures de l'historique contribuent aux mesures qu'elles ont enregistrées. Changer la référence nécessite de régénérer et d'examiner délibérément le protocole. Les comparaisons de temps nécessitent des machines comparables, des systèmes d'exploitation et des comptages de fils. La charge partagée-runner peut affecter les chronométrages.

<a id="evaluate-a-private-dataset"></a>

## Évaluer un ensemble de données privé

Annoter les cas indépendamment de l'inférence. Lister les classes dans l'ordre de checkpoints et les boîtes dans les coordonnées d'image originales avec des limites droite et inférieure exclusives. Chaque boîte est `[class, left, top, right, bottom]`. Une image 2D a un plan.

```json
{
  "classes": ["cell", "marker"],
  "cases": [
    {"image": "field.png", "planes": [[[0, 12, 14, 30, 32], [1, 50, 42, 64, 56]]]}
  ]
}
```

```sh
uv run --locked python -m benchmarks.count --weights /site/count.pt --manifest /site/evaluation/manifest.json --tile 640 --overlap 128 --output /site/reports/counting
```

Gardez des sorties privées sur place. Réutiliser un précédent `run.json` comme référence pour le même protocole. Pour comparer les différents points de contrôle, évaluer à la fois sur les mêmes cas retenus et enregistrer les empreintes digitales modifiées. Diviser par patient et rapporter les résultats spécifiques à l'hôpital pour examiner les différences entre les sites [Métriques rechargés](https://doi.org/10.1038/s41592-023-02151-z).

<a id="regenerate-the-synthetic-checkpoint"></a>

## Régénérer le point de contrôle synthétique

De `imaging/`, run `uv run --locked python benchmarks/train_fixture.py`. Avec les semences 274 il crée 96 champs de formation et 24 champs de validation, forme le détecteur compact pour 80 époques et réécrit les poids synthétiques dans `benchmarks/`. Commencez une nouvelle série de mesures lorsque les poids changent.

<a id="three-hospital-poisoning-detection"></a>

## Détection d'empoisonnements à trois hôpitaux

Exécutez les actions suivantes de `imaging/` pour rejouer la cohorte de segmentation synthétique gelée et ouvrir son histoire MLflow.

```sh
uv run --locked python -m benchmarks.poisoning
uv run --locked --extra tracking-server mlflow ui --backend-store-uri sqlite:///reports/poisoning/mlflow.db
```

Alpha, Beta et Gamma examinent chacun trois candidats et l'ensemble des candidats à chaque tour. Les 96 rondes fournissent 1,152 observations de l'examinateur. L'évaluateur lit les comptes de classes agrégées, les normes relatives à la mise à jour et la confusion liée aux retenues appariées par rapport à une politique fixe. Il applique les règles de la classe-drift, update-norm, Dice régression et de libération, puis rejoint un registre d'arbitrage stocké indépendamment. La signature, l'identité de l'inventaire et l'intégrité de l'agrégation sont des conditions préalables à ce rejouage de qualité. La suite d'intégration du logiciel exerce ces conditions préalables. [Protocole de publication](model-validation.md)

Un incident compte comme détecté lorsque le candidat ou l'agrégat d'une origine participante est mis en quarantaine. Le fait de bloquer une origine étrangère à elle seule est considéré comme un manque. Toute quarantaine dans un rond propre est faussement positive. Les taux par hôpital utilisent les arguments de cette origine, et un veto global ne comporte aucune attribution individuelle. Le rapport comprend les intervalles TP FN, FP, TN, dénominateurs et descriptifs 95% Wilson. Les sous-groupes subtils et coordonnés se chevauchent.

| Série synthétique congelée | Manifestations / rondes admissibles | Taux |
| --- | ---: | ---: |
| Cas détectés | 31 / 48 | 64.6% |
| Incidents subtils détectés | 19 / 36 | 52.8% |
| Détecté des incidents coordonnés | 19 / 24 | 79.2% |
| Détecté des incidents subtilement coordonnés | 7 / 12 | 58.3% |
| Fausses alertes dans des rondes propres | 10 / 48 | 20.8% |
| Fausses alertes lors des changements de cas-mélange bénins | 9 / 16 | 56.2% |

Interpréter les chiffres comme des mesures de régression sur des données agrégées synthétiques. Évaluer le rendement des hôpitaux séparément sur une cohorte définie de façon prospective et déterminée de façon indépendante. La strate cas-mélange mesure la fréquence à laquelle un changement légitime déclenche l'examen. Un changement de fréquence de catégorie et un changement de codage avec des fréquences préservées sont notés séparément.

Chaque exécution réussie produit `run.json`, `history.json` et `summary.md` dans `reports/poisoning/`. Pour chaque commit comparable, MLflow conserve les taux par hôpital et par sous-groupe, leurs intervalles et les effectifs. Modifier les règles, les observations, les étiquettes ou le calcul des scores démarre une nouvelle série. L’artefact GitHub `benchmark-anti-poisoning` conserve l’historique pendant 90 jours. Pour publier les résultats dans le MLflow de l’établissement, renseignez la variable du dépôt `MLFLOW_BENCHMARK_TRACKING_URI` et, si nécessaire, le secret `MLFLOW_BENCHMARK_TRACKING_TOKEN`. Les pushs sur `main` et les vérifications de commits de `main` après fusion peuvent y publier leurs mesures. Les pull requests enregistrent les leurs dans une base SQLite locale.

Pour un jury indépendant de trois sites, passez `--cohort /site/panel --output /site/results`. Utilisez les en-têtes dans le montage versionné, ronde opaque IDs, une contribution par origine plus l'agrégat, et des comptes de référence fixes par tour pour chaque site d'examen. Fournir des fichiers distincts `policy.json`, `observations.csv` et `adjudication.csv`. Gardez cette sortie sur le site. Les cohortes externes utilisent une expérience distincte MLflow et une base de données locale par défaut. Un `--tracking-uri` explicite sélectionne une autre destination [Cohorte congelée](../../imaging/benchmarks/poisoning_cohort) · [Suivi SQL de MLflow](https://mlflow.org/docs/latest/ml/tracking/tutorials/local-database/)
