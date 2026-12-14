# TP 25 à 32 · Vérifier un résultat avant de s’y fier

[English](../audit-labs.md) · **Français** · [Nederlands](../nl/audit-labs.md) · [Deutsch](../de/audit-labs.md)

[TP 1 à 8](drift-lab.md) · [TP 9 à 16](more-labs.md) · [TP 17 à 24](advanced-labs.md)

Choisissez un TP. Faites une prédiction à partir du tableau, puis dépliez le corrigé. Pour manipuler les réglages et télécharger votre carnet, ouvrez le TP interactif avec JavaScript activé. Hors ligne, ouvrez `docs/drift-lab.html`.

Les tableaux utilisent de petits échantillons publics. Nous avons créé les cadres, les erreurs simulées et les affirmations à vérifier pour ces TP. Chaque commande se lance depuis `imaging/` et utilise les données fournies. Au premier lancement, `uv` peut télécharger des dépendances.

## 25. Trois pièces, quatre détections

[Ouvrir le TP interactif](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/stitch)

Le détecteur simulé voit deux fois la pièce du milieu de cette photo de Pompéi. Choisissez le seuil d’IoU le plus élevé parmi ceux proposés qui permette de ne compter chaque pièce qu’une fois.

> Les deux cadres centraux ont la même hauteur. Leur intersection mesure 38 pixels de large et leur union 56. À partir du seuil choisi, l’atelier conserve la détection la plus sûre.

![Trois pièces de Pompéi](../practical-data/audit/coins.png)

| Seuil d’IoU | Cadres conservés |
| --- | --- |
| 0,4 | 3 |
| 0,6 | 3 |
| 0,8 | 4 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals stitch
```

<details>
<summary>Voir le corrigé</summary>

Choisissez 0,6. Le rapport 38/56 vaut environ 0,679. Les deux cadres centraux issus de tuiles différentes fusionnent à 0,4 et à 0,6. À 0,8, les quatre cadres restent en place.

Les tuiles commencent aux colonnes 0 et 52. La détection de score 0,95 l’emporte sur celle de score 0,80. L’atelier compare ici des détections de même classe provenant de tuiles différentes. Il préserve deux objets voisins vus sur la même tuile.

</details>

## 26. Retrouver l’aigle après un recadrage

[Ouvrir le TP interactif](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/crop)

Le cadre de l’aigle va de (110, 81) à (197, 302). La découpe de 160 × 250 pixels commence en (80, 60). Quelles valeurs faut-il soustraire pour garder le cadre au même endroit sur l’oiseau ?

> Le coin supérieur gauche de la découpe devient (0, 0). Appliquez la même translation aux deux coins du cadre.

![Aigle sur un perchoir](../practical-data/audit/eagle.png)

| À soustraire de x (px) | À soustraire de y (px) | Cadre local |
| --- | --- | --- |
| 0 | 0 | (110, 81) → (197, 302) |
| 0 | 60 | (110, 21) → (197, 242) |
| 60 | 0 | (50, 81) → (137, 302) |
| 60 | 60 | (50, 21) → (137, 242) |
| 80 | 0 | (30, 81) → (117, 302) |
| 80 | 60 | (30, 21) → (117, 242) |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals crop
```

<details>
<summary>Voir le corrigé</summary>

Soustrayez 80 en x et 60 en y. Le cadre va maintenant de (30, 21) à (117, 242). En soustrayant 60 sur les deux axes, le cadre tient aussi dans l’image, mais il se trouve 20 pixels trop à droite.

Le contrôle de l’atelier vérifie les limites et l’ordre des coordonnées. Le TP vérifie aussi la position par rapport au cadre d’origine. L’erreur affichée additionne les écarts absolus sur les deux axes.

</details>

## 27. Un meilleur Dice peut-il faire disparaître un chiffre ?

[Ouvrir le TP interactif](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/paired)

Sur les six chiffres de Semeion, le Dice moyen initial vaut 0,7809. Choisissez la variante qui améliore cette moyenne tout en conservant au moins un pixel commun avec chacun des six chiffres d’origine.

> Comparez les lignes chiffre par chiffre. Une prédiction vide pour un seul chiffre peut passer inaperçue dans la moyenne.

![Chiffres d’origine](../practical-data/audit/digits.png)

| Variante | Dice moyen | Chiffres sans recouvrement |
| --- | --- | --- |
| A | 0,8333 | 1 |
| B | 0,8064 | 0 |
| C | 0,6552 | 0 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals paired
```

<details>
<summary>Voir le corrigé</summary>

Choisissez B. Le Dice moyen monte à 0,8064 et chaque chiffre reste détecté. A atteint 0,8333, mais efface le zéro. C conserve les six chiffres avec une moyenne inférieure à la valeur initiale.

L’encre d’origine sert de masque. On efface une colonne sur trois à partir de la première pour la référence initiale et à partir de la deuxième pour B. C efface une colonne sur deux. Chaque chiffre compte une fois dans la comparaison appariée. Les suppressions sont simulées.

</details>

## 28. Que décrit l’étiquette d’une fenêtre Landsat ?

[Ouvrir le TP interactif](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/target)

Chaque fenêtre de 3 × 3 pixels possède quatre bandes et une seule étiquette pour son pixel central. Choisissez la tâche compatible avec ces annotations et la bande où le centre de la première fenêtre a la valeur la plus élevée.

> Un code de terrain au centre ne renseigne ni le contour ni le nombre d’objets dans la fenêtre. Comparez les valeurs centrales des quatre bandes.

| Bande | Pixel central |
| --- | --- |
| 1 | 92 |
| 2 | 112 |
| 3 | 118 |
| 4 | 85 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals target
```

<details>
<summary>Voir le corrigé</summary>

Choisissez la classification et la bande 3. La valeur centrale est 118, contre 92, 112 et 85 pour les autres bandes. Les six fenêtres ont chacune une classe cible.

Les attributs 17 à 20 de chaque ligne décrivent le centre. La vérification du profil porte sur le type d’annotation disponible. Elle ne permet pas de déduire la classe des huit pixels voisins ni de garantir qu’un modèle accepte quatre bandes.

</details>

## 29. Réparer une livraison de graines incomplète

[Ouvrir le TP interactif](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/balance)

Le jeu Seeds contient 70 graines de chacune des trois classes. Il en reste 70, 50 et 30 après un retrait simulé. Rétablissez le moins de lignes possible de la troisième classe pour ramener le plus grand écart à 8 points de pourcentage ou moins.

> Après chaque ajout, recalculez la proportion de chaque classe avec le nouveau total. Comparez-la à un tiers.

| Lignes rétablies | Effectifs par classe | Écart maximal (points) |
| --- | --- | --- |
| 0 | 70 / 50 / 30 | 13,3333 |
| 10 | 70 / 50 / 40 | 10,4167 |
| 20 | 70 / 50 / 50 | 7,8431 |
| 30 | 70 / 50 / 60 | 5,5556 |
| 40 | 70 / 50 / 70 | 7,0175 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals balance
```

<details>
<summary>Voir le corrigé</summary>

Rétablissez 20 lignes. Avec 70, 50 et 50 graines, la première classe représente 70/170 du lot. Son écart à un tiers vaut environ 7,84 points. Avec 10 lignes rétablies, l’écart atteint encore 10,42 points.

Essayez ensuite 30 puis 40 lignes. L’écart remonte car la deuxième classe reste sous-représentée. Le seuil de 8 points est un choix pédagogique. Une dérive de proportions ne permet pas à elle seule de conclure à un empoisonnement.

</details>

## 30. Garder la précision avant le chiffrement

[Ouvrir le TP interactif](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/fixed)

Divisez les trois niveaux sonores Airfoil de 126,201, 125,201 et 125,951 dB par le même nombre. Trouvez le diviseur qui respecte la plage de −32 à 32 et maintient l’erreur maximale après reconstruction sous 1 µdB.

> L’encodeur multiplie par 2²⁰ puis arrondit à l’entier le plus proche. Après décodage, il faut rétablir les unités initiales pour mesurer l’erreur.

| Diviseur | Maximum après division | Erreur maximale (µdB) |
| --- | --- | --- |
| 1 | 126,201 | Hors plage |
| 2 | 63,1005 | Hors plage |
| 4 | 31,55025 | 0,2136 |
| 8 | 15,77512 | 3,6011 |
| 16 | 7,88756 | 4,0283 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals fixed
```

<details>
<summary>Voir le corrigé</summary>

Divisez par 4. Le maximum passe à 31,55025 et l’erreur maximale vaut environ 0,2136 µdB. Le diviseur 2 laisse les valeurs hors plage. Avec 8, l’erreur remonte à 3,6011 µdB.

Le TP utilise la conversion en virgule fixe qui précède l’agrégation chiffrée. Les niveaux sonores servent d’exemples numériques. Aucun chiffrement ni calcul de moyenne acoustique n’est effectué.

</details>

## 31. Le bon chiffre dans la mauvaise colonne

[Ouvrir le TP interactif](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/cell)

Le 1er janvier 2011 à minuit, Bike Sharing indique 13 locations par des abonnés. Retrouvez la cellule qui justifie cette affirmation. Numérotez les lignes et les colonnes à partir de 1 en incluant les en-têtes.

> Le nombre 13 apparaît deux fois. Lisez aussi l’heure à gauche et le type de location en haut de la colonne.

| Heure | Occasionnels | Abonnés | Total |
| --- | --- | --- | --- |
| 0 | 3 | 13 | 16 |
| 1 | 8 | 32 | 40 |
| 2 | 5 | 27 | 32 |
| 3 | 3 | 10 | 13 |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals cell
```

<details>
<summary>Voir le corrigé</summary>

Choisissez la ligne 2 et la colonne 3. À la ligne 5, colonne 4, le même nombre correspond au total des locations à 3 h. Le contrôle rejette cette seconde cellule.

Le TP transforme quatre lignes du fichier CSV en grille, puis applique la vérification des cellules de l’atelier. Elle porte sur la valeur, les en-têtes et les cellules fusionnées. Ce test ne mesure pas la qualité d’une reconnaissance optique de caractères.

</details>

## 32. Justifier un chiffre dans une synthèse

[Ouvrir le TP interactif](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/citation)

Dans les fiches Auto MPG, retrouvez la consommation exprimée en miles par gallon de la Chevrolet Chevelle Malibu. Choisissez une valeur et un extrait qui identifie uniquement sa fiche et contient le nombre annoncé.

> Les fiches Chevrolet et Plymouth ont plusieurs mots et chiffres en commun. Vérifiez ce que la citation prouve lorsqu’elle est lue seule.

| # | Fiches sources |
| --- | --- |
| 1 | chevrolet chevelle malibu · 8 cyl · 18 mpg |
| 2 | buick skylark 320 · 8 cyl · 15 mpg |
| 3 | plymouth satellite · 8 cyl · 18 mpg |

| # | Extrait |
| --- | --- |
| A | 8 cyl · 18 mpg |
| B | chevrolet chevelle malibu |
| C | malibu · 8 cyl · 18 mpg |

```sh
uv run --locked --only-group demo python -m benchmarks.practicals citation
```

<details>
<summary>Voir le corrigé</summary>

Choisissez C et 18 mpg. L’extrait A apparaît aussi dans la fiche Plymouth. B nomme le bon véhicule, mais ne contient pas la valeur. C relie le modèle au nombre 18.

Les extraits reprennent les champs du fichier sous une forme abrégée. L’atelier vérifie que le passage cité est unique et que les nombres annoncés y figurent. Le sens complet de la phrase reste à vérifier par un lecteur. Aucun modèle génératif n’est sollicité.

</details>

## Données et licences

[Auteurs, transformations et empreintes](../practical-data/audit/SOURCES.txt)

- 25 · [Coins](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.coins)
- 26 · [Eagle](https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.eagle)
- 27 · [Semeion Handwritten Digit](https://archive.ics.uci.edu/dataset/178/semeion+handwritten+digit)
- 28 · [Statlog (Landsat Satellite)](https://archive.ics.uci.edu/dataset/146/statlog+landsat+satellite)
- 29 · [Seeds](https://archive.ics.uci.edu/dataset/236/seeds)
- 30 · [Airfoil Self-Noise](https://archive.ics.uci.edu/dataset/291/airfoil+self+noise)
- 31 · [Bike Sharing](https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset)
- 32 · [Auto MPG](https://archive.ics.uci.edu/dataset/9/auto+mpg)
