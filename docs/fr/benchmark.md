<a id="longitudinal-imaging-benchmarks"></a>

# Suivre les performances des modèles d’imagerie

[English](../benchmark.md) · **Français** · [Nederlands](../nl/benchmark.md) · [Deutsch](../de/benchmark.md)

Un essai distinct mesure la capacité de PDFium et de Docling à retrouver les résultats publiés, aussi bien dans les PDF natifs que dans les pages numérisées. [Évaluation de l’extraction PDF](pdf-extraction.md)

Pour vérifier une synthèse, figez les réponses et faites-les coter séparément par deux lecteurs. La [relecture locale des citations](../plans/decisions-atelier.fr.md) distingue le soutien apporté à une affirmation de l’utilité de chaque passage cité. Les avis manquants, les affirmations sans citation et les questions sans réponse restent visibles. Gardez les grilles sur le site.

Les benchmarks s’exécutent hors ligne sur CPU, avec des images synthétiques et les versions de bibliothèques du projet. La classification attribue une classe à l’image entière. La segmentation délimite le premier plan pixel par pixel. Le comptage vérifie le nombre d’objets détectés. La localisation mesure l’écart entre les cadres prédits et les annotations. L’essai de classification se lance en ligne de commande ou dans la CI. Les modèles de classification sont consultables dans le catalogue scientifique du portail. [De l’image au résultat](architecture.md#from-an-image-to-a-result)

<a id="segmentation-and-classification"></a>

## Segmentation et classification

```sh
cd imaging
uv sync --locked --python 3.15.2
uv run --locked python -m benchmarks.vision --baseline benchmarks/vision_reference.json
```

Chaque modèle s’entraîne sur 24 champs et en évalue 18 autres, six par classe (champ vide, cellule ou marqueur). Deux graines aléatoires distinctes déterminent les jeux d’entraînement et de test. Les annotations géométriques fournissent les masques. Les deux modèles utilisent le prétraitement des images et des masques de l’atelier avec Albumentations. Pour la segmentation, l’essai entraîne un U-Net de SMP avec un encodeur ResNet18 de timm. Pour la classification, il entraîne un ResNet18 de timm, avec normalisation par groupes et trois sorties. Dans les deux cas, une graine fixe l’initialisation des poids. L’entraînement dure cinq époques sur un seul thread CPU. Les champs de test servent exclusivement à l’évaluation.

| Mesure | Référence sur images synthétiques | Écart admis par rapport à la référence et au dernier commit comparable |
| --- | ---: | --- |
| Dice et IoU moyens du premier plan sur les masques de référence non vides | 0,9494 / 0,9040 | Baisse maximale de 0,04 / 0,05 |
| Images vides contenant au moins un pixel prédit au premier plan | 0 sur 6 | Aucune augmentation admise |
| Exactitude en classification, exactitude équilibrée et F1 macro | 1,0 pour les trois mesures | Baisse maximale de 0,04 par mesure |

L’exactitude équilibrée est la moyenne des rappels par classe. Le F1 macro accorde le même poids à chaque classe et pénalise le classifieur s’il en ignore une. Dans la matrice de confusion, les lignes représentent les classes réelles et les colonnes les classes prédites, dans l’ordre `empty`, `cell`, `marker`. Ces essais mesurent l’effet des changements logiciels. L’évaluation médicale nécessite une population cible indépendante.

L’artefact GitHub Actions `benchmark-segmentation-classification` regroupe les fichiers `run.json`, `comparison.json`, `history.json` et `summary.md` du répertoire `reports/segmentation-classification/`. Il précise le commit, les versions logicielles, le matériel, les empreintes des jeux de données et le protocole d’entraînement. Les durées portent sur une passe complète d’inférence après préchauffage. Le rapport donne les mesures individuelles, la médiane et le 95e percentile. Comparez les durées sur des machines équivalentes. Si les données ou le protocole changent, vérifiez la nouvelle référence. Utilisez `--history path/to/history.json` pour reproduire une comparaison dans le temps. [Référence versionnée](../../imaging/benchmarks/vision_reference.json)

<a id="compare-training-augmentation-and-explain-a-prediction"></a>

### Mesurer l’effet de l’augmentation des données et expliquer une prédiction

Lancez les deux commandes depuis `imaging/` sur le même commit. La première fournit le résultat témoin. La seconde utilise la référence propre à l’augmentation des données et écrit les résultats dans `augmentation/`.

```sh
uv run --locked python -m benchmarks.vision --baseline benchmarks/vision_reference.json --explain-case 1
uv run --locked python -m benchmarks.vision --augmentation --control reports/segmentation-classification/run.json --baseline benchmarks/augmentation_reference.json --explain-case 1
```

Pour chaque champ d’entraînement, une graine fixe la transformation appliquée. Il peut s’agir d’une translation allant jusqu’à 8 %, avec éventuellement un changement de luminosité ou de contraste. L’image et son masque subissent la même transformation spatiale, avec interpolation au plus proche voisin pour le masque. Les deux essais partagent les mêmes cas d’origine, champs de test, classes, poids initiaux et nombre d’époques. La CI conserve leurs historiques et l’écart entre les scores appariés. Sur ces images synthétiques, le Dice passe de 0,9494 à 0,9510 et l’IoU de 0,9040 à 0,9067. Les deux classifieurs reconnaissent les 18 champs. Sur une population de patients, il faut évaluer séparément l’effet de transformations adaptées au contexte clinique. [Référence avec augmentation](../../imaging/benchmarks/augmentation_reference.json) · [Transformations utilisées à l’entraînement](../../imaging/workshop_ml/training.py)

Le fichier `run.json` donne la précision, la sensibilité et la spécificité calculées sur l’ensemble des pixels. Pour chaque classe d’image, il fournit aussi le F1 et l’effectif. Si le classifieur ne prédit jamais une classe, sa précision vaut zéro. Pour calculer la spécificité d’une classe, les autres classes constituent les négatifs. Lisez ces scores avec la matrice de confusion. Le débit en champs par seconde est calculé à partir du temps médian après préchauffage. Le rapport indique aussi l’utilisation du CPU, de la mémoire et du système de fichiers temporaire. [Définition des mesures](observabilite.md#worker-resources-and-network-traffic)

L’option `--explain-case 1` sélectionne le deuxième champ du jeu de test. Le répertoire `class-explanation/` contient le champ, sa carte d’occlusion et les variations de probabilité de la classe initialement prédite. [Interpréter l’explication](model-validation.md#explain-a-case-locally)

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

## Reproduire le benchmark public de comptage

```sh
cd imaging
uv sync --locked --python 3.15.2
uv run --locked python -m benchmarks.count --baseline benchmarks/reference.json
```

Le jeu comporte huit champs et 18 formes annotées réparties en deux classes. Il comprend un champ vide, des objets adjacents et des tuiles qui se chevauchent. Le détecteur compact d’Ultralytics a été entraîné sur d’autres images synthétiques. Le dépôt conserve les données de test, les annotations, l’architecture, les poids figés au format safetensors et la référence. Par défaut, le CPU effectue une passe de préchauffage puis cinq passes chronométrées. Les options `--repeats` et `--threads` règlent le nombre de répétitions et de threads.

| Métrique | Définition |
| --- | --- |
| MAE | Différence absolue moyenne entre les nombres prévus et annotés par champ |
| MAE par classe et MAE macro | Erreur absolue moyenne par classe sur tous les champs, puis moyenne de ces erreurs entre classes |
| RMSE et taux de comptage exact | Racine de l’erreur quadratique moyenne et proportion de champs dont le total est exact, champs vides compris |
| Biais par classe | Moyenne des différences signées entre les nombres prédits et annotés |
| Précision, rappel, faux positifs et faux négatifs | Appariement de boîtes de même classe par confiance décroissante, avec un seuil d’IoU de 0,5 |
| Latence médiane et 95e percentile | Durée de la lecture, de l’inférence, de l’élimination des doublons et de l’écriture des résultats après chargement et préchauffage du modèle |

Lors de l’essai de référence, le détecteur a retrouvé les 18 objets et ajouté un faux positif. Le comptage est exact sur sept champs sur huit. La MAE vaut **0,125 objet par champ** et la RMSE **0,354**. Un objet manqué et une fausse détection peuvent se compenser dans le total. Examinez aussi les erreurs de détection. [Référence de comptage](../../imaging/benchmarks/reference.json)

<a id="read-the-history"></a>

## Lire l’historique

À chaque push ou pull request, le workflow consulte les 60 exécutions réussies les plus récentes de la branche de référence. Dans cette fenêtre, il retient au plus les six derniers lancements par push ou déclenchement manuel. Pour chaque benchmark, il reprend le premier artefact contenant un fichier `history.json` non vide et y ajoute les mesures du commit testé. GitHub Actions conserve `benchmark-comptage` pendant 90 jours. Si aucune des exécutions retenues ne fournit l’historique, la comparaison repose sur la référence du dépôt, même si un artefact plus ancien existe encore.

| Fichier dans `reports/benchmark/` | Contenu |
| --- | --- |
| `run.json` | Résultats par classe, durées individuelles, versions, processeur, threads, commit, date UTC et empreintes des données et des poids |
| `comparison.json` | Écarts par rapport au commit comparable précédent et à la référence versionnée |
| `history.json` | Historique des mesures, sans doublons pour un même commit et un même protocole |
| `summary.md` | Synthèse des mesures et des régressions |

```sh
uv run --locked python -m benchmarks.count --history reports/benchmark/history.json --baseline benchmarks/reference.json
```

Pour comparer les scores, conservez les mêmes images, poids, résolution, chevauchement des tuiles et seuils. La CI échoue si la MAE ou la RMSE augmente de plus de 0,125, si le taux de comptage exact baisse de plus de 0,125 ou si la précision ou le rappel baisse de plus de 0,03. Pour les anciens résultats, la comparaison porte sur les mesures disponibles. Si vous modifiez la référence, régénérez et révisez le protocole. Pour comparer les durées, vérifiez aussi le matériel, le système d’exploitation, le nombre de threads et la charge des machines partagées.

<a id="evaluate-a-private-dataset"></a>

## Évaluer un ensemble de données privé

Annotez les cas indépendamment des prédictions. Énumérez les classes dans l’ordre utilisé par les poids du modèle et donnez les boîtes dans les coordonnées de l’image d’origine. Les limites droite et inférieure sont exclues. Une boîte s’écrit `[class, left, top, right, bottom]`. Une image 2D correspond à un seul plan.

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

Conservez les résultats privés à l’hôpital. Vous pouvez réutiliser un `run.json` antérieur comme référence si le protocole est identique. Pour comparer deux jeux de poids, évaluez-les sur les mêmes cas réservés au test et enregistrez leurs empreintes respectives. Répartissez les cas par patient et présentez les résultats par établissement pour examiner les écarts entre sites. [Metrics Reloaded](https://doi.org/10.1038/s41592-023-02151-z)

<a id="regenerate-the-synthetic-checkpoint"></a>

## Régénérer les poids du détecteur synthétique

Depuis `imaging/`, lancez `uv run --locked python benchmarks/train_fixture.py`. Avec la graine 274, le script génère 96 champs d’entraînement et 24 champs de validation. Il entraîne le détecteur compact pendant 80 époques puis réécrit les poids dans `benchmarks/`. Un changement de poids marque le début d’une nouvelle série de mesures.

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

Sur ces 20 séries, V3 a détecté moins d’incidents que V2 dans 10 séries, autant dans 3 et davantage dans 7. V3 a produit moins de fausses alertes dans 15 séries, autant dans 3 et davantage dans 2.

Dans le tableau **Paired changes across panels**, l’écart V3 contre V2 est le taux de V3 moins celui de V2 dans chaque série simulée. Un écart positif de détection correspond à davantage d’incidents détectés. Un écart négatif de fausses alertes correspond à moins de tours sains signalés. Chaque série admissible compte une fois dans la médiane et dans le décompte des baisses, égalités et hausses. Les séries sans tour admissible sont exclues pour cet indicateur. L’écart agrégé pondère les séries selon leur nombre de tours admissibles. Le minimum et le maximum décrivent les séries observées. Deux graines successives réutilisent un flux aléatoire dans des rôles différents, ce qui justifie de donner à cette étendue une interprétation descriptive. Les écarts par graine figurent sous `panel_deltas_pp` dans `run.json`. Pour l’interprétation des simulations répétées, voir [Morris, White et Crowther (2019)](https://doi.org/10.1002/sim.8086). [NumPy et le chevauchement des flux aléatoires](https://numpy.org/doc/stable/reference/random/parallel.html#sequence-of-integer-seeds)
