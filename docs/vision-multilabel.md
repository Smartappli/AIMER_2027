# AIMER 2027 · Benchmark multi-label CPU

Ce protocole compare YOLO26n-cls et ResNet18 sur des figures géométriques. Il utilise Ultralytics 8.4.260, version introduite par la [PR 220](https://github.com/Smartappli/AIMER_2027/pull/220).

## Lancer et vérifier

Linux x86-64, Python 3.15.2, uv 0.14.0. Prévoir un compilateur C/C++ pour les paquets distribués en source. La première synchronisation nécessite l’accès aux index des dépendances. Une fois l’environnement installé, aucun poids externe ni service de données n’est nécessaire.

```bash
cd imaging
uv python install 3.15.2
uv lock --check
uv sync --locked --no-dev
uv pip check
export NO_ALBUMENTATIONS_UPDATE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export YOLO_OFFLINE=true YOLO_AUTOINSTALL=false HF_HUB_OFFLINE=1
uv run --no-sync python -m benchmarks.multilabel_environment
uv run --no-sync python -m unittest discover -s tests -p test_vision_benchmark.py -v
AIMER_MULTILABEL_INTEGRATION=1 uv run --no-sync python -m unittest discover -s tests -p test_vision_multilabel.py -v

# Essai rapide facultatif, sans valeur comparative
uv run --no-sync python -m benchmarks.vision_multilabel --smoke --output reports/ml-smoke

# Six entraînements, répertoire de sortie obligatoirement neuf
uv run --no-sync python -m benchmarks.vision_multilabel --seeds 41 42 43 --repeats 128 --output reports/vision-multilabel
uv run --no-sync python -m benchmarks.check_multilabel reports/vision-multilabel/run.json --export reports/ml-phantoms
```

Le contrôle recalcule les métriques et les résumés à partir des sorties enregistrées, régénère les images et compare leurs empreintes. Il ne peut pas mesurer rétrospectivement la mémoire. L’option `--export` écrit des PNG et un CSV des étiquettes.

## Protocole et choix de comparaison

- Le [benchmark existant](https://github.com/Smartappli/AIMER_2027/blob/main/imaging/benchmarks/vision.py) garde ses trois classes exclusives, l’entropie croisée, la segmentation, ses variantes, ses seuils et son historique. Les résultats multi-label ont un nom de protocole et un répertoire propres. Les anciens scores ne sont pas directement comparables.
- La version 8.4.260 désigne le paquet Ultralytics. Le modèle choisi est YOLO26n-cls, variante nano CPU, avec la [tête de classification multi-label](https://github.com/ultralytics/ultralytics/blob/v8.4.260/ultralytics/nn/modules/head.py) activée. ResNet18 reprend timm et GroupNorm. Le code instancie les réseaux sans préentraînement et emploie la même boucle PyTorch. Il n’utilise ni détecteur, ni boîtes pour la perte, ni entraîneur automatique Ultralytics.
- Les images RGB 64 × 64 utilisent le moteur de rendu du dépôt. Les deux sorties sont ordonnées `cell, marker`. Les quatre états vide, cellule, marqueur et les deux valent respectivement 00, 10, 01 et 11. Chaque état apparaît 48 fois à l’apprentissage et 32 fois au test. Les positions et le bruit sont tirés séparément. Le marqueur peut recouvrir au plus un quart de la boîte de la cellule. Un doublon pixel à pixel bloque l’exécution.
- Graines des données 274 et 7331. Tenseurs float32 dans [0,1], sans augmentation. Cinq époques, lots de six, AdamW à 0,0003 et décroissance 0,01. BCEWithLogitsLoss sur les deux logits bruts, sans pondération. Dernière époque conservée. Seuil fixé à 0,5 inclus avant le test, sans réglage ni recalibration. Les deux réseaux voient exactement le même ordre de lots pour une graine donnée, contrôlé par SHA-256.
- Chaque graine pilote l’initialisation et le mélange. L’ordre de passage des réseaux alterne. Les écarts-types sont calculés sur trois entraînements, avec le même test. Ils n’estiment pas la variabilité sur une autre population. Les écarts appariés sont calculés par graine, dans le sens YOLO moins ResNet.

## Indicateurs

| Champ | Définition |
|---|---|
| mAP | Moyenne des deux AP de classification sur les probabilités. Somme des incréments de rappel pondérés par la précision, regroupement des scores égaux. Aucune IoU. |
| macro_f1, macro_sensitivity, macro_specificity | Moyenne des deux mesures par étiquette. F1 = 2VP/(2VP+FP+FN), sensibilité = VP/(VP+FN), spécificité = VN/(VN+FP). Le JSON contient aussi les valeurs micro et les quatre effectifs par étiquette. |
| macro_brier | Moyenne des erreurs quadratiques entre probabilités et cibles binaires. Une valeur basse est préférable. |
| macro_ece | Écart absolu pondéré entre probabilité moyenne et fréquence positive par intervalle, puis moyenne des étiquettes. Dix intervalles de largeur 0,1, borne gauche incluse, 1 dans le dernier. Effectifs et fréquences dans reliability. |
| exact_match, both_recall, empty_fpr | Deux décisions justes, deux étiquettes retrouvées parmi les cas mixtes, au moins une fausse alerte parmi les vides. |
| median_ms, p95_ms | Latence unitaire en millisecondes, CPU à un fil PyTorch, mode évaluation, sigmoïde comprise. Huit passages de chauffe puis prédictions de référence, 128 passages chronométrés et contrôlés. P95 au rang supérieur. Lecture, préparation et métriques exclues. |
| peak_rss_mib, state_mib | Pic résident du processus depuis son lancement jusqu’à la fin de l’inférence, imports et apprentissage inclus. Chaque couple modèle-graine démarre dans un processus neuf avec les mêmes imports. Le second chiffre couvre seulement les paramètres et tampons persistants. Un Mio vaut 2²⁰ octets. |
| train_seconds | Temps de la boucle d’entraînement, conversion initiale des tenseurs et construction de l’optimiseur incluses. |

## CI et dépendances

Le [workflow facultatif](../.github/workflows/vision-multilabel.yml) se déclenche uniquement par `workflow_dispatch` avec accès en lecture. Il lance les tests historiques et une paire courte d’intégration. Cocher `full` pour exécuter les six entraînements, vérifier puis archiver le rapport et le diagnostic d’environnement. Aucun seuil de performance ne bloque la CI.

Le verrou inclut opencv-python via Ultralytics et opencv-python-headless via Albumentations. Les deux distributions 5.1.0.95 fournissent le même chemin binaire. Les installations locales ont chargé respectivement la variante Qt5 pour la PR et la variante sans interface pour main corrigé. Les versions déclarées sont identiques. Comparer les empreintes produites par `benchmarks.multilabel_environment` avant d’interpréter de petits écarts de temps ou de mémoire. La génération des images et le calcul des scores utilisent NumPy et Pillow. Le diagnostic effectue une conversion OpenCV et vérifie aussi l’opérateur NMS compilé de TorchVision.

## Mesures locales du 29 décembre 2026

Les six entraînements ont utilisé le verrou du commit `dd5031779a6c6dab6315ada07e805b41c79e7589` de la PR 220 et cette extension locale, sur AMD EPYC 9V74, sous Linux x86-64. Ces observations descriptives ne fixent aucun seuil de régression.

CPU, un fil, 192 images d’entraînement et 128 de test. Graines [41, 42, 43].
Moyenne ± écart-type entre initialisations. Δ = YOLO − ResNet.
Les erreurs, les durées et la mémoire se minimisent.

| Indicateur | YOLO26n-cls | ResNet18 | Δ apparié |
|---|---:|---:|---:|
| mAP | 0.99199 ± 0.00632 | 1.00000 ± 0.00000 | -0.00801 ± 0.00632 |
| macro_f1 | 0.94340 ± 0.01195 | 1.00000 ± 0.00000 | -0.05660 ± 0.01195 |
| macro_sensitivity | 0.91667 ± 0.03854 | 1.00000 ± 0.00000 | -0.08333 ± 0.03854 |
| macro_specificity | 0.97396 ± 0.02744 | 1.00000 ± 0.00000 | -0.02604 ± 0.02744 |
| macro_brier | 0.04035 ± 0.00605 | 0.00017 ± 0.00003 | 0.04018 ± 0.00605 |
| macro_ece | 0.05887 ± 0.01862 | 0.00843 ± 0.00044 | 0.05044 ± 0.01865 |
| exact_match | 0.89062 ± 0.02067 | 1.00000 ± 0.00000 | -0.10938 ± 0.02067 |
| both_recall | 0.70833 ± 0.12630 | 1.00000 ± 0.00000 | -0.29167 ± 0.12630 |
| empty_fpr | 0.00000 ± 0.00000 | 0.00000 ± 0.00000 | 0.00000 ± 0.00000 |
| peak_rss_mib | 487.26302 ± 0.42856 | 674.70703 ± 8.04252 | -187.44401 ± 7.62384 |
| state_mib | 5.88953 ± 0.00000 | 42.63892 ± 0.00000 | -36.74940 ± 0.00000 |
| train_seconds | 15.35269 ± 2.36329 | 60.87617 ± 6.71259 | -45.52348 ± 8.55741 |
| median_ms | 8.33892 ± 1.37373 | 32.45939 ± 11.08079 | -24.12046 ± 10.03427 |
| p95_ms | 20.53500 ± 3.35462 | 79.28953 ± 36.82859 | -58.75453 ± 35.99397 |

**ResNet18 a reconnu les deux objets sur les 32 images mixtes à chacune des trois initialisations.** YOLO26n-cls a réussi sur 19, 22 puis 27 images sur 32. Sur ses 28 omissions cumulées, il manque 16 fois la cellule et 12 fois le marqueur. Chaque image de test est réutilisée pour les trois graines. La mAP de YOLO atteint 0,9920 malgré ces omissions car elle mesure la qualité du classement par étiquette sur tous les seuils. Le rappel conjoint exige que les deux probabilités atteignent 0,5 sur la même image.

Sur cette machine, la moyenne des latences médianes de YOLO est de 8,34 ms contre 32,46 ms pour ResNet18. L’écart moyen de pic résident est de 187,44 Mio en faveur de YOLO. Les mesures proviennent d’un environnement partagé, avec d’autres opérations locales pendant une partie du benchmark. La latence varie fortement entre les exécutions. Refaire les mesures sur le matériel cible avant de dimensionner un déploiement.

Les couleurs des deux objets sont fixes, les formes sont simples, le fond est artificiel et les états sont équilibrés. Les scores parfaits de ResNet18 signalent un effet plafond. Le résultat ne mesure aucune performance clinique. La calibration observée vaut pour la prévalence synthétique du test.
