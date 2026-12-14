# TP 17 à 24 · De la lecture d’images à la recherche par similarité

[English](../advanced-labs.md) · **Français** · [Nederlands](../nl/advanced-labs.md) · [Deutsch](../de/advanced-labs.md)

[TP 1 à 8](drift-lab.md) · [TP 9 à 16](more-labs.md) · [TP 25 à 32](audit-labs.md) · Un meilleur score moyen peut-il masquer la disparition d’un chiffre ?

Choisissez un TP. Faites une prédiction à partir du tableau, puis dépliez le corrigé. Pour manipuler les réglages et télécharger votre carnet, ouvrez le TP interactif avec JavaScript activé. Hors ligne, ouvrez `docs/drift-lab.html`.

Les tableaux proviennent d’échantillons publics. Les réglages des fichiers, les masques, la répartition des observations et la règle de prédiction sont conçus pour les TP. Pour reproduire un calcul, lancez sa commande depuis `imaging/`. Au premier lancement, `uv` peut télécharger des dépendances. Les données sont fournies.

## 17. Retrouver les gris d’origine dans une image DICOM

[Ouvrir le TP interactif](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/polarity)

Dans cet exemple, chaque niveau de gris L de l’image HRF est enregistré sous la forme 255 − L. Choisissez la polarité et le décalage qui ramènent l’erreur absolue moyenne à zéro.

> Le lecteur de l’atelier ajoute d’abord le décalage. Avec MONOCHROME1, il change ensuite le signe. Suivez un pixel de valeur 38.

| Polarité | Décalage | Niveaux de gris | Erreur absolue moyenne |
| --- | --- | --- | --- |
| MONOCHROME2 | 0 | 126 … 217 | 56,3231 |
| MONOCHROME2 | -255 | -129 … -38 | 198,6797 |
| MONOCHROME1 | 0 | -217 … -126 | 255 |
| MONOCHROME1 | -255 | 38 … 129 | 0 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals polarity
```

<details>
<summary>Voir le corrigé</summary>

Choisissez MONOCHROME1 et −255. Le pixel de valeur 38 est stocké à 217. Le décalage donne −38, puis le changement de signe restitue 38. On retrouve les niveaux 38 à 129 sur toute l’image.

Le fichier DICOM est créé pour ce TP. Le lecteur applique ici une pente de 1. L’aperçu limite l’affichage à la plage 0–255, alors que le calcul conserve les valeurs négatives.

</details>

## 18. Un masque de la bonne taille tombe-t-il au bon endroit ?

[Ouvrir le TP interactif](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/geometry)

Sur trois coupes de rein de souris, l’image et le masque font tous deux 160 × 160 × 3 voxels. Réglez l’espacement et l’origine sur l’axe x pour autoriser le comptage des voxels du masque.

> Le premier centre de voxel est à 0 µm et le dernier à 197,16 µm. Combien d’intervalles séparent 160 centres ?

| Espacement en x (µm) | Origine en x (µm) | Dernier centre (µm) |
| --- | --- | --- |
| 1,24 | 0 | 197,16 |
| 1,24 | 24,8 | 221,96 |
| 2,48 | 0 | 394,32 |
| 2,48 | 24,8 | 419,12 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals geometry
```

<details>
<summary>Voir le corrigé</summary>

Réglez l’origine à 0 µm et l’espacement à 1,24 µm. Les 159 intervalles couvrent 197,16 µm. Les grilles coïncident et le masque compte 8 695 voxels sur les trois coupes.

Décalez ensuite l’origine de 24,8 µm. Les dimensions restent identiques, mais le dernier centre passe à 221,96 µm. L’atelier suspend le comptage. Le masque pédagogique retient les intensités d’au moins 128.

</details>

## 19. Quelle case éclaircit la photo de Chelsea quand on la cache ?

[Ouvrir le TP interactif](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/occlusion)

Cachez une des neuf cases de la photo du chat. Essayez le noir puis la moyenne de chaque canal. Trouvez la plus forte hausse de luminosité moyenne de l’image.

> L’écart vaut le score initial moins le score après masquage. Cherchez donc la valeur la plus négative. Comptez les cases de gauche à droite, ligne par ligne.

| Case | Noir | Moyenne de chaque canal |
| --- | --- | --- |
| 1 | 0,05285 | 0,00262 |
| 2 | 0,04405 | -0,00617 |
| 3 | 0,04787 | -0,00236 |
| 4 | 0,04731 | -0,00292 |
| 5 | 0,0458 | -0,00443 |
| 6 | 0,04971 | -0,00052 |
| 7 | 0,05596 | 0,00573 |
| 8 | 0,0472 | -0,00303 |
| 9 | 0,0613 | 0,01107 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals occlusion
```

<details>
<summary>Voir le corrigé</summary>

Remplacez la case 2, au milieu de la première ligne, par la moyenne de chaque canal. L’écart vaut environ −0,0062. Le remplacement éclaircit cette zone sombre. Avec du noir, les neuf écarts sont positifs.

Le score est la moyenne des composantes RVB ramenées entre 0 et 1. On teste la sensibilité du score au choix du remplissage. Aucun classifieur n’intervient.

</details>

## 20. Deux masques ont changé de place

[Ouvrir le TP interactif](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/inventory)

Comparez les exports B et C à la référence A. Tous comptent autant de pixels blancs sur deux extraits de rétine. Quel export a rompu les associations entre images et masques ?

> Comparez les empreintes des paires. Inverser l’ordre des lignes conserve chaque paire intacte.

| Export | Pixels blancs | Empreinte des paires |
| --- | --- | --- |
| A | 23391 | a2c9ea15 |
| B | 23391 | a2c9ea15 |
| C | 23391 | a8a4a7f4 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals inventory
```

<details>
<summary>Voir le corrigé</summary>

Choisissez C. Les masques de a et de b sont intervertis. L’empreinte change malgré un total identique de 23 391 pixels blancs. B inverse seulement l’ordre des lignes et conserve l’empreinte de A.

Chaque masque retient les pixels dont la composante verte dépasse 84. Ces masques ne décrivent aucune structure anatomique. Une empreinte différente signale aussi un éventuel réencodage des fichiers. Examinez les paires avant de conclure.

</details>

## 21. Huit observations, quatre personnes et une fuite de données

[Ouvrir le TP interactif](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/subjects)

Répartissez les deux observations en position assise des participants 3 et 5. Gardez quatre observations par groupe et ne laissez personne à la fois dans l’entraînement et dans le test.

> Retrouvez la ligne de marche de chaque personne. Un téléphone peut enregistrer plusieurs activités d’une même personne.

| Participant | Activité | Groupe |
| --- | --- | --- |
| 1 | Marche | Entraînement |
| 1 | Position assise | Entraînement |
| 3 | Marche | Entraînement |
| 3 | Position assise | ? |
| 5 | Marche | Test |
| 5 | Position assise | ? |
| 6 | Marche | Test |
| 6 | Position assise | Test |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals subjects
```

<details>
<summary>Voir le corrigé</summary>

Envoyez la ligne du participant 3 vers l’entraînement et celle du 5 vers le test. On obtient les participants 1 et 3 d’un côté, 5 et 6 de l’autre. Inverser ces choix donne aussi quatre lignes par groupe, mais deux personnes en commun.

Nous avons construit ce partage à partir de huit couples participant–activité du seul lot d’entraînement UCI HAR. Le TP ne porte aucun jugement sur le partage publié.

</details>

## 22. Combien de fleurs faut-il pour passer sous un millimètre ?

[Ouvrir le TP interactif](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/bootstrap)

Prenez les 5, 10, 20 puis 50 premières fleurs Setosa du jeu Iris. Trouvez le plus petit effectif proposé qui ramène la largeur de l’intervalle bootstrap à 95 % de la longueur moyenne des pétales sous 1 mm.

> Soustrayez la borne basse de la borne haute. Les premières fleurs du fichier peuvent se ressembler davantage que les suivantes.

| Fleurs | Longueur moyenne (mm) | Intervalle à 95 % (mm) |
| --- | --- | --- |
| 5 | 14 | 13,4 … 14,6 |
| 10 | 14,5 | 13,9 … 15,2 |
| 20 | 14,35 | 13,74875 … 14,95 |
| 50 | 14,64 | 14,16 … 15,1 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals bootstrap
```

<details>
<summary>Voir le corrigé</summary>

Choisissez 50 fleurs. La moyenne vaut 14,64 mm et l’intervalle va de 14,16 à 15,10 mm, soit 0,94 mm de large. De 5 à 10 fleurs, la largeur passe au contraire de 1,20 à 1,30 mm.

Pour chaque effectif, l’atelier tire 2 000 échantillons de même taille avec remise et conserve les quantiles 2,5 % et 97,5 % des moyennes. La graine vaut 2027. On suppose les lignes indépendantes. Cette expérience sur les premières lignes ne fixe aucune taille minimale universelle.

</details>

## 23. Le meilleur score est-il comparable ?

[Ouvrir le TP interactif](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/protocol)

Sur les 178 vins, une règle prédit la classe 3 si la teneur en flavonoïdes multipliée par un facteur est inférieure au seuil. Retrouvez le rapport qui conserve les deux identifiants de référence.

> Comparez séparément les empreintes de la règle et du protocole. Un seul changement suffit pour rompre la comparaison.

| Seuil × facteur | Règle | Protocole | Prédictions justes |
| --- | --- | --- | --- |
| Référence | 560da471 | 12a143cd | — |
| 1,5 × 1 | cde45a6a | 12a143cd | 165 |
| 1,5 × 2 | cde45a6a | 58c92062 | 156 |
| 2 × 1 | 560da471 | 12a143cd | 146 |
| 2 × 2 | 560da471 | 58c92062 | 166 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals protocol
```

<details>
<summary>Voir le corrigé</summary>

Choisissez le seuil 2 et le facteur 1. Les deux empreintes concordent et 146 réponses sont justes. Le facteur 2 donne 166 bonnes réponses au même seuil, mais modifie le protocole.

Nous utilisons les mêmes lignes dans les quatre essais. Une règle pédagogique tient lieu de modèle. L’atelier compare les identifiants SHA-256 déclarés. Ils ne prouvent pas que le calcul décrit a été exécuté.

</details>

## 24. Retrouver le manchot sans écrire son nom

[Ouvrir le TP interactif](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/search)

L’index contient les caractéristiques de six animaux du jeu Zoo. Placez le manchot en tête avec une similarité cosinus supérieure à 0,90. Les noms sont exclus de la recherche.

> Essayez d’abord « plumes » et « aquatique ». Quel caractère distingue le manchot du canard dans ces données ?

| Termes de recherche | Premier résultat | Cosinus |
| --- | --- | --- |
| nageoires, aquatique | Bar | 0,839 |
| plumes, vole | Poule | 0,964 |
| plumes, aquatique | Manchot | 0,839 |
| plumes, aquatique, prédateur | Manchot | 0,965 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals search
```

<details>
<summary>Voir le corrigé</summary>

Choisissez « plumes, aquatique, prédateur ». Le manchot arrive en tête avec 0,965. Les deux premiers termes suffisent à le placer en tête, mais avec seulement 0,839.

Les libellés traduits correspondent aux mots anglais du fichier. L’atelier projette les descriptions et la requête dans le même espace puis compare leurs directions. Le score dépend des six fiches indexées et ne représente pas une probabilité.

</details>

## Données et licences

[Auteurs, transformations et empreintes](../practical-data/fieldwork/SOURCES.txt)

- 17 · [HRF](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.microaneurysms)
- 18 · [Kidney](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.kidney)
- 19 · [Chelsea](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.chelsea)
- 20 · [Retina](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.retina)
- 21 · [UCI HAR](https://archive.ics.uci.edu/dataset/240/human+activity+recognition+using+smartphones)
- 22 · [Iris](https://archive.ics.uci.edu/dataset/53/iris)
- 23 · [Wine](https://archive.ics.uci.edu/dataset/109/wine)
- 24 · [Zoo](https://archive.ics.uci.edu/dataset/111/zoo)
