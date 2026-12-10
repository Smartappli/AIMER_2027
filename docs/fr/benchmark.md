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

<a id="low-contrast-images-and-tiled-object-localization"></a>

## Images à faible contraste et localisation d’objets par tuiles

À chaque pull request, le workflow d’imagerie exécute deux benchmarks supplémentaires sur CPU avec des images synthétiques. Les références enregistrées décrivent ces jeux d’essai. Les performances cliniques nécessitent une évaluation indépendante.

`benchmark-low-contrast` entraîne un classifieur ResNet-18 et un modèle de segmentation U-Net sur 24 champs. Le contraste est ramené à 60 % autour du gris moyen sur 18 champs de test distincts, six par classe. Le rapport donne la matrice de confusion, le F1 macro et le score de Brier multiclasse pour la classification, ainsi que Dice, IoU et le F1 des contours avec une tolérance d’un pixel pour la segmentation. En plus des contrôles existants, la CI échoue si le Brier augmente ou si le F1 des contours baisse de plus de 0,05.

`benchmark-localization` évalue le détecteur YOLO figé sur huit champs, dont un vide, pour 18 objets annotés. Les tuiles de 128 pixels se chevauchent sur 64 pixels. La précision et le rappel reposent sur des appariements un à un de même classe, calculés séparément aux seuils d’IoU de 0,50 et 0,75. Le rapport donne l’IoU moyen des boîtes et la distance moyenne entre centres au seuil de 0,50, ainsi que l’erreur absolue moyenne de comptage pour les champs à zéro, un ou deux, et au moins trois objets. Les tolérances sont de 0,05 de baisse pour la précision et le rappel à 0,75, de 0,03 de baisse pour l’IoU moyen, de 0,5 pixel de hausse pour la distance entre centres et de 0,5 de hausse pour l’erreur de comptage de chaque groupe.

Pour les images à faible contraste, la référence par défaut provient du runner GitHub AMD EPYC. Le fichier contient aussi la mesure du poste Intel. L’historique compare les exécutions ayant la même configuration CPU et les mêmes versions des bibliothèques, car le réentraînement du U-Net peut faire varier les contours selon le processeur.

Lancez les deux commandes depuis `imaging/`. GitHub Actions conserve les rapports et leur historique pendant 90 jours. Les temps d’exécution sont fournis à titre indicatif.

```bash
uv run --locked --extra rag python -m benchmarks.vision --low-contrast --baseline benchmarks/contrast_reference.json
uv run --locked --extra rag python -m benchmarks.count --localization --overlap 64 --baseline benchmarks/localization_reference.json --output reports/imaging-challenges/localization
```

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

## Détection des empoisonnements dans trois hôpitaux

Alpha, Beta et Gamma évaluent chacun les trois modèles proposés et leur agrégat sur leurs propres données de validation. Chaque série comprend 48 incidents synthétiques et 48 tours sains. Les règles V1 et V2 reçoivent les mêmes effectifs par classe, normes de mise à jour et mesures de validation pour une série donnée. Le benchmark consulte les étiquettes de référence après la décision du détecteur.

Avec V1, un seul hôpital peut bloquer un candidat en cas de dépassement d’un seuil strict. V2 conserve ce veto et bloque aussi le candidat si deux hôpitaux constatent indépendamment une baisse plus faible de la même métrique. Deux scanners d’un même hôpital comptent pour une voix. Dans le profil alternatif du benchmark, le seuil de variation des fréquences de classes est multiplié par 1,5 et celui de la norme de mise à jour par 1,25. Les seuils stricts du score Dice sont conservés. Si on ajoute seulement le vote en gardant tous les seuils historiques, on détecte 38 incidents sur 48 et on déclenche 11 fausses alertes sur 48 tours sains dans la série historique.

| Mesure | Série historique V1 | Série historique V2 | Réplication V1 | Réplication V2 |
| --- | ---: | ---: | ---: | ---: |
| Incidents détectés | 31 / 48 | 36 / 48 | 32 / 48 | 41 / 48 |
| Incidents discrets détectés | 19 / 36 | 24 / 36 | 20 / 36 | 29 / 36 |
| Incidents coordonnés détectés | 19 / 24 | 20 / 24 | 18 / 24 | 22 / 24 |
| Fausses alertes lors de tours sains | 10 / 48 | 8 / 48 | 5 / 48 | 1 / 48 |

Un incident est détecté si le modèle d’un hôpital concerné ou l’agrégat est placé en quarantaine. Si seul un hôpital étranger à l’incident est bloqué, l’incident est compté comme manqué. Toute quarantaine sur un tour sain est un faux positif. Les incidents discrets et coordonnés peuvent se recouper. La réplication produit de nouvelles observations synthétiques avec le même générateur et la graine `20270413`. Une évaluation clinique exige des données hospitalières et une appréciation indépendante des cas.

Depuis `imaging/`, exécutez les deux politiques puis ouvrez leur base MLflow commune.

```sh
uv run --locked python -m benchmarks.poisoning --policy benchmarks/poisoning_cohort/policy.json --output reports/poisoning/v1 --tracking-uri sqlite:///poisoning-comparison.sqlite
uv run --locked python -m benchmarks.poisoning --policy benchmarks/poisoning_cohort/policy-corroborated.json --output reports/poisoning/v2 --compare-baseline reports/poisoning/v1/run.json --tracking-uri sqlite:///poisoning-comparison.sqlite
uv run --locked --extra tracking-server mlflow ui --backend-store-uri sqlite:///poisoning-comparison.sqlite
```

Pour reproduire la seconde série, ajoutez `--replication-seed 20270413` aux **deux** commandes de benchmark. Utilisez `reports/poisoning/replication/v1` et `reports/poisoning/replication/v2` comme dossiers de sortie et transmettez le nouveau `run.json` de V1 à `--compare-baseline`.

Ouvrez l’expérience `aimer/benchmark/poisoning` dans MLflow. L’exécution V2 conserve l’identifiant de l’exécution V1, les effectifs par hôpital et par sous-groupe, les taux, les intervalles de Wilson à 95 % et les écarts appariés. Les rapports JSON et Markdown se trouvent dans le dossier de sortie choisi. La CI conserve l’artefact `benchmark-anti-poisoning` pendant 90 jours. Pour publier les résultats de `main` dans le MLflow de l’établissement, renseignez la variable `MLFLOW_BENCHMARK_TRACKING_URI` et, si nécessaire, le secret `MLFLOW_BENCHMARK_TRACKING_TOKEN`.

Pour évaluer des cas jugés indépendamment, utilisez `--cohort /site/panel --output /site/results` avec trois fichiers distincts respectant les en-têtes de l’exemple, `policy.json`, `observations.csv` et `adjudication.csv`. Conservez ces résultats sur place. Les cohortes externes utilisent une expérience MLflow distincte. [Fichiers d’exemple](../../imaging/benchmarks/poisoning_cohort) · [Contrôles avant diffusion](model-validation.md)

### Vingt réplications appariées

Chaque politique a reçu les mêmes observations dans chacune des 20 nouvelles séries synthétiques (graines 937100 à 937119). V3 reprend les seuils stricts de V2. Pour un même modèle, elle exige une baisse du score Dice supérieure aux deux tiers du seuil strict local dans deux hôpitaux ou supérieure au tiers de ce seuil dans les trois.

| Mesure | V1 historique | V2 par défaut dans le benchmark | V3 en option |
| --- | ---: | ---: | ---: |
| Incidents détectés | 591 / 960 (61,6 %) | 719 / 960 (74,9 %) | 700 / 960 (72,9 %) |
| Incidents discrets détectés | 364 / 720 (50,6 %) | 483 / 720 (67,1 %) | 465 / 720 (64,6 %) |
| Incidents coordonnés détectés | 378 / 480 (78,8 %) | 414 / 480 (86,3 %) | 409 / 480 (85,2 %) |
| Incidents à la fois discrets et coordonnés détectés | 151 / 240 (62,9 %) | 178 / 240 (74,2 %) | 174 / 240 (72,5 %) |
| Fausses alertes lors de tours sains | 142 / 960 (14,8 %) | 118 / 960 (12,3 %) | 84 / 960 (8,8 %) |
| Fausses alertes lors d’un changement bénin de population | 124 / 320 (38,8 %) | 87 / 320 (27,2 %) | 70 / 320 (21,9 %) |

Par rapport à V2, V3 produit 34 fausses alertes de moins et détecte 19 incidents de moins, dont 18 incidents discrets. V2 reste le profil par défaut du benchmark synthétique. Chaque hôpital choisit explicitement sa politique avant de l’enregistrer pour une étude. Pour reproduire la comparaison depuis `imaging/`, exécutez la commande suivante et ouvrez l’expérience `aimer/benchmark/poisoning-replications` dans MLflow.

```sh
uv run --locked python -m benchmarks.poisoning_replications --first-seed 937100 --replications 20 --tracking-uri sqlite:///poisoning-comparison.sqlite
```
