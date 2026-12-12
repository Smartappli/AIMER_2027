# Localisation sur les examens positifs du centre de Rome

## Échantillon et critères fixés avant l’inférence

La version 2 de REAL-Colon répertorie quinze examens à l’Ospedale Nuovo Regina Margherita de Rome. Nous retenons **les onze examens ayant au moins une lésion enregistrée**, soit 46 lésions au registre. Chaque vidéo correspond à un patient. Les trois moyennes de modèles proviennent du même tour sur Kvasir-SEG en Norvège, avec les statistiques de normalisation et les empreintes des modèles de la [comparaison interne](predictions.fr.md). Les quatre examens romains du [test de fausses alertes](centre-externe.fr.md) sont disjoints de cet échantillon positif. [Article de Biffi et al.](https://doi.org/10.1038/s41597-024-03359-0) · [Données REAL-Colon v2, CC BY 4.0](https://doi.org/10.25452/figshare.plus.22202866.v2) · [Registre du centre](https://clinicaltrials.gov/study/NCT04884581)

Pour chaque examen, le programme vérifie la présence d’un XML identifiable pour chaque trame et retient les numéros pour lesquels une boîte de lésion a une surface visible. Il trie ces numéros par ordre temporel puis découpe cette liste en dix strates de rang. Chaque strate fournit le premier JPEG admissible rencontré dans l’ordre des membres de l’archive. Les images couvrent ainsi plusieurs moments de visibilité d’une lésion. De longues séquences annotées peuvent contribuer davantage qu’une brève apparition. Les identifiants de lésions servent à compter combien figurent effectivement dans l’échantillon. La règle de sélection utilise exclusivement les annotations et la structure de l’archive. [Acquisition reproductible](real_colon_positive_frames.py)

La première tentative d’acquisition, avant toute inférence, rejetait tout débordement de boîte. Elle s’est arrêtée sur des annotations qui dépassent le champ, dont l’ordonnée maximale 1 085 dans une image de hauteur 1 080 (002-002, trame 21 456). La version retenue conserve les coordonnées originales, compte les débordements, mesure la partie visible et consigne toute boîte dont l’intersection avec l’image est vide. Une trame avec uniquement de telles boîtes n’est pas éligible. L’export COCO des auteurs utilise les différences entre bornes pour la largeur et la hauteur. Sur la grille d’entrée à 96 × 96 pixels, nous comptons une cellule lorsque son centre reprojeté appartient au rectangle de bornes inférieures inclusives et de bornes supérieures exclusives. Une boîte visible trop petite pour contenir un centre de cellule reste au dénominateur des boîtes et compte comme non touchée. [Convention des auteurs, export COCO](https://github.com/cosmoimd/real-colon-dataset/blob/7735f377c3f6f912188d9a50d2e79d470538c3bd/export_coco_format.py)

Le premier plan est défini par un logit strictement supérieur à zéro. Nous mesurons la fréquence des images où le masque touche une boîte et le nombre d’instances de boîtes touchées. Un modèle marquant presque toute l’image peut toucher la plupart des boîtes. Deux mesures éclairent cet effet : la fraction de pixels marqués hors de l’union des boîtes et le nombre d’images où le pixel au logit maximal tombe dans une boîte. En cas d’égalité, nous retenons la première position en ordre ligne-colonne. Le point fixe à la ligne et à la colonne d’indice 48 (premier indice 0) fournit un témoin de centrage indépendant de l’image. Ces références rectangulaires ne permettent pas d’établir l’exactitude des contours. L’échantillonnage de trames déjà positives ne mesure ni le délai de détection ni la sensibilité par procédure. [Programme de mesure](external_box_localization.py)

## Résultats

Les 432 343 fichiers XML des onze examens étaient présents. Parmi eux, 87 979 trames comportaient au moins une boîte de lésion visible, pour 92 231 occurrences de boîtes et 46 identifiants de lésions. Le contrôle a relevé 328 boîtes débordant de l’image, toutes partiellement visibles. Aucune trame n’a été exclue pour géométrie entièrement hors champ. Les 110 images sélectionnées comprennent 113 occurrences de boîtes et 43 des 46 lésions enregistrées. Toutes les boîtes de l’échantillon contiennent au moins un centre de cellule. Aucun des 110 RGB distincts après redimensionnement ne correspond à une image de Kvasir-SEG. [Rapport par image et par examen](real-colon-box-localization.json)

| Modèle | Images où le masque touche une boîte, sur 110 | Boîtes touchées, sur 113 | Images où le pic tombe en boîte, sur 110 | Part des pixels marqués hors des boîtes |
| --- | ---: | ---: | ---: | ---: |
| Clair par effectif | 91 | 93 | 15 | 336 856 / 366 979 (91,79 %) |
| Clair plafonné | 93 | 94 | 20 | 304 956 / 334 389 (91,20 %) |
| BGV plafonné | 93 | 94 | 20 | 304 957 / 334 390 (91,20 %) |

Le point central fixe se trouve dans une boîte sur **19 images sur 110**. Pour le modèle plafonné, le point de score maximal réussit seul sur dix images, contre neuf pour le point central seul. Les boîtes couvrent 4,33 % des pixels de l’échantillon. L’intersection fréquente d’un grand masque avec une boîte apporte donc un éclairage différent de la position de son maximum. Ces observations complètent les 115 alertes sur 120 images du même centre sans lésion annotée. [Examens négatifs](centre-externe.fr.md)

Quand les poids passent des effectifs bruts aux poids plafonnés, 62 076 cellules changent de classe sur les 110 masques. Trois images gagnent une intersection avec au moins une boîte et une en perd. Lorsque les poids restent plafonnés, une seule cellule change entre clair et BGV. Elle se situe hors des boîtes dans l’image 10 168 de l’examen 002-005. Les nombres de boîtes touchées et de pics en boîte restent les mêmes dans chaque examen.

### Incertitude entre examens

Une analyse descriptive secondaire, décidée après le calcul principal, rééchantillonne les **onze procédures entières** avec remise. Chacune apporte dix trames. Pour chaque contraste, on prend les onze différences de comptes par procédure et on calcule par convolution entière la distribution de leur somme sur les 11¹¹ = 285 311 670 611 échantillons ordonnés possibles. Chaque échantillon comprend onze tirages indépendants de procédures. Ce calcul exhaustif ne nécessite aucune graine aléatoire. Pour chaque borne (2,5 % et 97,5 %), on prend la plus petite somme dont la fréquence cumulée atteint ou dépasse le percentile demandé. Diviser cette somme par 110 donne la différence de fréquence.

| Différence appariée de fréquence | Écart observé (points de pourcentage) | Intervalle bootstrap (points) |
| --- | ---: | ---: |
| Masque touchant une boîte, clair plafonné moins clair par effectif | +1,82 | −1,82 à +6,36 |
| Pic en boîte, clair plafonné moins clair par effectif | +4,55 | −0,91 à +10,00 |
| Pic en boîte, clair plafonné moins point central fixe | +0,91 | −7,27 à +10,00 |

Ces intervalles caractérisent la variabilité sous rééchantillonnage des procédures observées. Les images, le choix des trames, la graine d’apprentissage et le centre restent fixes. La possibilité de détecter une lésion au cours d’un examen complet, la forme réelle du contour et la généralisation à d’autres centres exigent d’autres références.

## Reproduction

Préparer les trois fichiers d’agrégat, le ZIP de Kvasir-SEG et le moteur Linux comme dans la [recette des examens négatifs](centre-externe.fr.md#reproduction). Depuis la racine du dépôt, choisir un nouveau répertoire pour l’acquisition publique, puis lancer l’inférence hors réseau.

```sh
python3 docs/etat-art/experience/real_colon_positive_frames.py real-colon-positive

docker run --rm --network none --entrypoint python \
  -e PYTHONPATH=/study -e OMP_NUM_THREADS=1 -e OPENBLAS_NUM_THREADS=1 -e MKL_NUM_THREADS=1 \
  -v "$(cd ../aimer-bgv-12c7045/imaging && pwd):/study:ro" \
  -v "$PWD/docs/etat-art/experience:/protocol:ro" -v "$PWD/kvasir-input:/data:ro" \
  -v "$PWD/real-colon-positive:/rome:ro" -v "$PWD/reproduction-bgv:/out" aimer-bgv:12c7045 \
  /protocol/external_box_localization.py /rome /out/averages /data/kvasir-seg.zip /out/rome-positive.json
```
