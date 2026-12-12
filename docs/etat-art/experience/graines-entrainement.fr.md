# Modèles locaux et moyennes sur trois entraînements appariés

Nous reprenons la partition publiée de Kvasir-SEG et les quatre examens négatifs de Rome. Les entrées, la taille de l’image, le seuil et le nombre d’époques sont identiques dans les trois essais. Les graines 41, 42 et 43 commandent l’initialisation et l’ordre des lots du modèle commun. Les sites A, B et C utilisent respectivement la graine du modèle commun augmentée de 1, 2 et 3 pour mélanger leurs lots. Cette variation conjointe permet de décrire la dispersion des résultats à partition fixe. Elle ne permet pas de séparer l’effet de l’initialisation de celui de l’ordre des images. [Kvasir-SEG, Jha et al.](https://doi.org/10.1007/978-3-030-37734-2_37) · [REAL-Colon, Biffi et al.](https://doi.org/10.1038/s41597-024-03359-0)

## Comparateurs et budget

Le modèle commun effectue deux époques sur 128 images, soit 128 mises à jour AdamW par lots de deux. À partir de ce même état, A parcourt une fois ses 528 images (264 mises à jour), B ses 160 images (80) et C ses 64 images (32). La préparation d’un tour représente 504 mises à jour au total, dont 128 communes. A, B et C gardent chacun les poids et les statistiques de normalisation appris sur leur site pour prédire. Les trois moyennes portent sur les mêmes poids locaux et conservent les statistiques de normalisation du modèle commun. Une différence entre déploiement local et agrégé peut donc tenir à la fois aux poids et aux statistiques de normalisation. Les trois modèles locaux disposent de budgets différents.

Pour chaque graine, le moteur produit la moyenne en clair par effectif, la moyenne en clair plafonnée et la moyenne plafonnée obtenue après agrégation chiffrée des 14 328 209 paramètres, ouverture et vérification. La phase d’agrégation chronométrée comprend les trois moyennes, les clés fraîches, les parts d’ouverture, la vérification des numérateurs et l’écriture des fichiers. Les durées dépendent de la machine et de la charge des autres processus.

Sur Kvasir-SEG, nous calculons le Dice pour chaque image de validation puis faisons la moyenne des 120 valeurs. Une moyenne fédérée est comparée à chaque modèle local sur les mêmes images. Le rapport donne l’effectif des améliorations, des dégradations et des égalités. À Rome, une image est marquée dès qu’un pixel a un logit strictement positif. Nous calculons la fréquence de marquage sur chacune des quatre procédures, puis refaisons le calcul en retirant successivement chaque procédure entière. L’étendue de ces quatre valeurs mesure la dépendance au choix des examens. Elle ne constitue pas un intervalle de confiance pour une population de patients. [Partition et seuil](predictions.fr.md) · [Choix des examens et des trames](centre-externe.fr.md)

## Reproduction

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
