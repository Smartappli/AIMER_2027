# Les trois moyennes dessinent-elles le même masque ?

L’essai reprend une seule mise à jour fédérée. Il compare les masques produits par trois fichiers de modèle sur les mêmes images. Le premier contraste change uniquement les poids attribués aux sites. Le second conserve les poids plafonnés et mesure l’effet de la chaîne de calcul en point fixe, de l’ouverture BGV et de la conversion finale en binaire32. Les images sont traitées en clair après ouverture de la somme.

## Données et protocole fixé avant la mesure

Les images et les masques de Kvasir-SEG proviennent de la distribution de Simula. Le dépôt MediaEval des auteurs fournit 880 identifiants pour l’apprentissage et 120 pour la validation. Ces 120 images sont réservées à l’évaluation finale de cet essai. Elles ne servent ni à entraîner un modèle, ni à régler le seuil ou les hyperparamètres, ni à choisir un tour. La séparation porte sur les images. Les listes ne donnent pas les identifiants nécessaires pour établir l’indépendance des patients. [Jha et al., MMM 2020](https://doi.org/10.1007/978-3-030-37734-2_37) · [Données et conditions de réutilisation](https://datasets.simula.no/kvasir-seg/) · [Partition fournie par les auteurs](https://github.com/DebeshJha/2020-MediaEval-Medico-polyp-segmentation/tree/d594c08b7f3a1cc40ef878284b5fc29de822bf18/kvasir-seg-train-val)

Nous réservons 128 images de développement à l’apprentissage du modèle commun, puis répartissons les autres entre trois sites simulés de tailles inégales. Les 528, 160 et 64 images des sites A, B et C sont attribuées par tri des empreintes SHA-256 des identifiants préfixés par `aimer-v1/`. Le modèle commun prend les 128 premières, B les 160 suivantes, C les 64 suivantes et A les restantes. Le contrôle des entrées exige 1 000 identifiants distincts et 1 000 vues RGB distinctes après redimensionnement. Cette asymétrie permet d’observer le plafonnement sur les mêmes contributions. Chaque site part du même U-Net à encodeur ResNet18 et entraîne localement tous les paramètres pendant une époque. Le modèle commun est entraîné pendant deux époques à partir d’une initialisation aléatoire. L’entraînement emploie la recette de l’atelier (AdamW, taux d’apprentissage de 0,0003, lots de deux, perte logistique binaire, sans augmentation). Les graines sont 41 pour l’initialisation commune, puis 42, 43 et 44 pour les entraînements locaux. Les trois moyennes conservent les mêmes statistiques de normalisation du modèle commun. Les effectifs bruts sont (528, 160, 64) et les poids plafonnés (224, 160, 64).

Chaque vue complète est ramenée à 96 × 96 pixels. Le redimensionnement RGB utilise l’interpolation bilinéaire et le masque le plus proche voisin. Une intensité du masque de référence d’au moins 128 désigne le premier plan. Pour chaque image, un logit strictement positif désigne le premier plan prédit. Le rapport donne le Dice moyen par image, le nombre de masques qui diffèrent, le nombre de pixels reclassés et l’écart maximal entre probabilités. Ces mesures sont descriptives. Un changement de pixel se lit sur la grille d’inférence. Le Dice vaut 1 si les deux masques sont vides.

## Résultats sur les images réservées

Les trois modèles ont été évalués sur les mêmes 120 images. Tous les masques de référence contenaient du premier plan après redimensionnement. La grille d’évaluation comprend 1 105 920 pixels. Le moteur a chiffré les 14 328 209 paramètres de chaque contribution et vérifié les numérateurs ouverts avant de produire le modèle final. Le rapport contient les empreintes des sept états numériques (parent, trois sites, trois moyennes), les partitions et les observations par image. [Rapport JSON](held-out-predictions.json) · [Programme de comparaison](prediction_comparison.py) · [Entraînement et données](held_out_predictions.py)

| Comparaison sur les mêmes images | Masques modifiés | Pixels reclassés | Écart maximal de probabilité | Variation moyenne du Dice par image |
| --- | ---: | ---: | ---: | ---: |
| Clair par effectif → clair plafonné | 120 / 120 | 64 476 | 0,624709 | +0,013667 |
| Clair plafonné → BGV plafonné | 0 / 120 | 0 | 0,00002435 | 0 |
| Clair par effectif → BGV plafonné | 120 / 120 | 64 476 | 0,624708 | +0,013667 |

Le Dice moyen par image vaut **0,371815** pour la moyenne par effectif, **0,385482** pour la moyenne plafonnée en clair et **0,385482** pour sa version BGV. Avec le plafonnement, le Dice augmente sur 92 images et diminue sur 28. En cumulant les intersections et les surfaces avant de calculer le Dice, on obtient respectivement 0,404143, 0,416081 et 0,416081.

À poids plafonnés identiques, les probabilités en binaire32 diffèrent à 1 081 336 positions, avec un écart absolu moyen de 0,0000008535 sur l’ensemble de la grille. Aucune de ces différences ne change la décision au seuil fixé. La comparaison couvre un entraînement et un tour, trois groupes simulés et des vues redimensionnées. Les 120 références contiennent un polype. Une [évaluation indépendante à Rome](centre-externe.fr.md) décrit les fausses alertes par image sur des examens sans lésion annotée. Les conséquences pour les patients restent à étudier.

Deux exécutions complètes en conteneurs distincts, depuis l’initialisation jusqu’à l’inférence, ont produit des rapports identiques octet par octet. Chaque exécution a généré de nouvelles clés BGV. L’empreinte SHA-256 du rapport au format UTF-8 avec fins de ligne LF est `7586962e09eaa742a1687abd1c0bb7325f18170e7bbba9039dfb9133274109ed`. Les valeurs décrivent cette configuration CPU.

Les [trois entraînements appariés](graines-entrainement.fr.md) reprennent ce protocole et incluent les trois modèles locaux comme témoins. Les deux volets de Rome documentent séparément les [fausses alertes sur des images négatives](centre-externe.fr.md) et la [localisation sur les images positives](centre-positif.fr.md).

## Reproduire la comparaison

Construire l’image Docker et le répertoire de sortie indiqués dans la [recette BGV](README.md#reproduire-sur-linux-avec-docker). Télécharger les données auprès des auteurs pour un usage de recherche conforme à leurs conditions. La commande vérifie l’empreinte SHA-256 du ZIP et de chaque liste avant l’entraînement. Les données restent en lecture seule. Prévoir au moins 8 Gio temporaires dans le système de fichiers du conteneur pour le calcul sur le modèle complet.

```sh
mkdir -p kvasir-input
curl -fL https://datasets.simula.no/downloads/kvasir-seg.zip -o kvasir-input/kvasir-seg.zip
split_url="https://raw.githubusercontent.com/DebeshJha/2020-MediaEval-Medico-polyp-segmentation/d594c08b7f3a1cc40ef878284b5fc29de822bf18/kvasir-seg-train-val"
for part in train val; do
  curl -fL "$split_url/$part.txt" -o "kvasir-input/$part.txt"
done
docker run --rm --network none --entrypoint python \
  -e PYTHONPATH=/study -e AIMER_FHE_BIN=/usr/local/bin/aimer-fhe \
  -e OMP_NUM_THREADS=1 -e OPENBLAS_NUM_THREADS=1 -e MKL_NUM_THREADS=1 \
  -v "$(cd ../aimer-bgv-12c7045/imaging && pwd):/study:ro" \
  -v "$PWD/docs/etat-art/experience:/protocol:ro" -v "$PWD/kvasir-input:/data:ro" \
  -v "$PWD/reproduction-bgv:/out" aimer-bgv:12c7045 \
  /protocol/held_out_predictions.py /data/kvasir-seg.zip /data /out/held-out-predictions.json
```
