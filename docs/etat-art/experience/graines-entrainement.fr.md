# Modèles locaux et moyennes sur trois entraînements appariés

Nous reprenons la partition publiée de Kvasir-SEG et les quatre examens négatifs de Rome. Les entrées, la taille de l’image, le seuil et le nombre d’époques sont identiques dans les trois essais. Les graines 41, 42 et 43 commandent l’initialisation et l’ordre des lots du modèle commun. Les sites A, B et C utilisent respectivement la graine du modèle commun augmentée de 1, 2 et 3 pour mélanger leurs lots. Cette variation conjointe permet de décrire la dispersion des résultats à partition fixe. Elle ne permet pas de séparer l’effet de l’initialisation de celui de l’ordre des images. [Kvasir-SEG, Jha et al.](https://doi.org/10.1007/978-3-030-37734-2_37) · [REAL-Colon, Biffi et al.](https://doi.org/10.1038/s41597-024-03359-0)

## Comparateurs et budget

Le modèle commun effectue deux époques sur 128 images, soit 128 mises à jour AdamW par lots de deux. À partir de ce même état, A parcourt une fois ses 528 images (264 mises à jour), B ses 160 images (80) et C ses 64 images (32). La préparation d’un tour représente 504 mises à jour au total, dont 128 communes. A, B et C gardent chacun les poids et les statistiques de normalisation appris sur leur site pour prédire. Les trois moyennes portent sur les mêmes poids locaux et conservent les statistiques de normalisation du modèle commun. Une différence entre déploiement local et agrégé peut donc tenir à la fois aux poids et aux statistiques de normalisation. Les trois modèles locaux disposent de budgets différents.

Pour chaque graine, le moteur produit la moyenne en clair par effectif, la moyenne en clair plafonnée et la moyenne plafonnée obtenue après agrégation chiffrée des 14 328 209 paramètres, ouverture et vérification. La phase d’agrégation chronométrée comprend les trois moyennes, les clés fraîches, les parts d’ouverture, la vérification des numérateurs et l’écriture des fichiers. Les trois essais archivés se déroulaient en parallèle dans des conteneurs distincts sur le même hôte CPU. Les durées dépendent de cette charge et du matériel.

Sur Kvasir-SEG, nous calculons le Dice pour chaque image de validation puis faisons la moyenne des 120 valeurs. Une moyenne fédérée est comparée à chaque modèle local sur les mêmes images. Le rapport donne l’effectif des améliorations, des dégradations et des égalités. À Rome, une image est marquée dès qu’un pixel a un logit strictement positif. Nous calculons la fréquence de marquage sur chacune des quatre procédures, puis refaisons le calcul en retirant successivement chaque procédure entière. L’étendue de ces quatre valeurs mesure la dépendance au choix des examens. Elle ne constitue pas un intervalle de confiance pour une population de patients. [Partition et seuil](predictions.fr.md) · [Choix des examens et des trames](centre-externe.fr.md)

## Résultats

Chaque cellule donne, pour une graine, le Dice moyen sur les 120 images positives de Kvasir-SEG et le nombre de trames négatives signalées sur 120 à Rome. Les scores du tableau sont arrondis à quatre décimales. Les trois rapports donnent les effectifs entiers par trame. [Graine 41](seed-41.json) · [Graine 42](seed-42.json) · [Graine 43](seed-43.json)

| Modèle | Graine 41 (Dice / alertes) | Graine 42 (Dice / alertes) | Graine 43 (Dice / alertes) |
| --- | ---: | ---: | ---: |
| Site A | 0,2533 / 70 | 0,3126 / 80 | 0,3196 / 83 |
| Site B | 0,3190 / 78 | 0,2324 / 95 | 0,0754 / 24 |
| Site C | 0,3350 / 90 | 0,3606 / 113 | 0,1830 / 82 |
| Moyenne par effectif en clair | 0,3718 / 115 | 0,3246 / 120 | 0,3184 / 115 |
| Moyenne plafonnée en clair | 0,3855 / 115 | 0,3460 / 120 | 0,3832 / 117 |
| Moyenne plafonnée BGV | 0,3855 / 115 | 0,3460 / 120 | 0,3832 / 117 |

La moyenne plafonnée en clair dépasse chacun des trois modèles locaux en Dice moyen pour les graines 41 et 43. Pour la graine 42, le modèle du site C obtient un meilleur Dice moyen que cette moyenne fédérée. Passer de C à la moyenne améliore le score sur 52 images et le réduit sur 68 (différence moyenne −0,01461). Au centre externe, pour chaque graine, la moyenne plafonnée signale davantage de trames négatives que chacun des modèles locaux. Un bon classement sur les masques de polypes de Kvasir-SEG ne suffit donc pas à prévoir le classement sur les trames négatives de Rome.

Entre clair plafonné et BGV, respectivement 0, 2 et 3 pixels changent de classe sur les images de Kvasir-SEG pour les graines 41, 42 et 43. Sur les trames négatives de Rome, les nombres correspondants sont 2, 0 et 1. Chaque comparaison porte sur 1 105 920 positions. Les deux méthodes plafonnées donnent exactement les mêmes décisions d’alerte par image à Rome pour chaque graine. Pour le modèle plafonné, retirer successivement un examen laisse une proportion de trames signalées comprise entre 95,6 et 96,7 % à la graine 41, exactement 100 % à la graine 42, et entre 96,7 et 98,9 % à la graine 43.

Le temps d’entraînement mesuré va de 212,3 à 213,1 s par graine et celui des trois moyennes avec vérification de 145,5 à 146,7 s. Les trois graines réutilisent les mêmes 120 images internes et les mêmes quatre patients externes. Leurs résultats mesurent la variation liée à ces entraînements et n’augmentent pas l’effectif clinique. Les identifiants patient manquent pour Kvasir-SEG, ce qui empêche d’y estimer une incertitude entre patients.

## Reproduction

Une seconde exécution complète de la commande ci-dessous pour la graine 42, avec de nouvelles clés BGV, a reproduit toutes les empreintes des modèles, les observations par image et les résumés. Seules les durées mesurées diffèrent entre les deux fichiers de résultats.

Préparer les entrées Kvasir-SEG dans `kvasir-input`, les quatre examens dans `real-colon-input`, le moteur à la révision `12c7045` et son image suivant la [recette externe](centre-externe.fr.md#reproduction). Depuis la racine du dépôt, exécuter la boucle ci-dessous. Le script contrôle les empreintes des données et reproduit les sept états numériques du premier essai pour la graine 41. Les fichiers contiennent les effectifs par image dans l’ordre des six modèles précisé par `model_order_in_frame_arrays`. Les valeurs de Dice sont recalculables à partir des intersections et des surfaces.

```sh
for seed in 41 42 43; do
  docker run --rm --network none --entrypoint python \
    -e PYTHONPATH=/study -e AIMER_FHE_BIN=/usr/local/bin/aimer-fhe \
    -e OMP_NUM_THREADS=1 -e OPENBLAS_NUM_THREADS=1 -e MKL_NUM_THREADS=1 \
    -v "$(cd ../aimer-bgv-12c7045/imaging && pwd):/study:ro" \
    -v "$PWD/docs/etat-art/experience:/protocol:ro" -v "$PWD/kvasir-input:/data:ro" \
    -v "$PWD/real-colon-input:/rome:ro" -v "$PWD/reproduction-bgv:/out" aimer-bgv:12c7045 \
    /protocol/training_seeds.py /data/kvasir-seg.zip /data /rome "$seed" "/out/seed-$seed.json"
done
```
