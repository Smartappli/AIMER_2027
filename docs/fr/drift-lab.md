# Un score stable peut-il cacher une dérive ?

[English](../drift-lab.md) · **Français** · [Nederlands](../nl/drift-lab.md) · [Deutsch](../de/drift-lab.md)

Deux caméras, un seul tableau de bord. Le Dice de l’hôpital reste à 0,5 depuis la dernière séance. Vous avez le temps de vérifier une caméra avant la suivante. Laquelle choisissez-vous ?

[Résolvez les huit énigmes dans votre navigateur](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/swap). Choisissez l’une des trois réponses pour découvrir l’explication. Vous pouvez changer de langue sans perdre vos réponses. Si vous rechargez la page, elles s’effacent.

Pour jouer hors ligne, ouvrez le fichier `docs/drift-lab.html` de votre copie du projet dans un navigateur avec JavaScript activé, puis choisissez votre langue. Le quiz reprend les résultats calculés à l’avance avec Python sur des images fictives.

Ouvrez **Images et masques** pour comparer l’annotation à la prédiction. Dans l’exercice 7, repérez les deux masques de même taille qui ne se recouvrent pas.

Pour reproduire les résultats, lancez les commandes ci-dessous depuis le dossier `imaging/` avec `uv` installé. Le premier lancement peut télécharger les dépendances de l’atelier. Chaque commande crée de petites images et leurs masques dans un dossier temporaire, exécute la comparaison puis efface ces fichiers. Les prédictions sont simulées. Vous pouvez essayer sans données de patients, sans modèle entraîné et sans compte hospitalier. Le groupe `demo` se limite aux outils de lecture d’images et de calcul nécessaires à ces exercices.

Lisez les flèches de la période de référence vers la période actuelle. `S/*` désigne le site entier, `S/A` et `S/B` ses appareils. `no_overlap` donne la part des cas positifs entièrement manqués. `false_alarm` indique la part des cas négatifs avec une prédiction positive. `null` signale l’absence de cas éligibles. L’aperçu arrondit les valeurs.

## 1. Quelle caméra vérifier en premier ?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap
```

| Appareil | Intensité | Dice |
| --- | --- | --- |
| S/* | 50 → 50 | 0,5 → 0,5 |
| S/A | 30 → 70 | 1 → 0 |
| S/B | 70 → 30 | 0 → 1 |

<details>
<summary>Voir la réponse</summary>

Commencez par A. Son Dice passe de 1 à 0 pendant que celui de B passe de 0 à 1. L’intensité augmente de 30 à 70 sur A et diminue d’autant sur B. Les moyennes du site masquent les deux changements. Vérifiez les réglages d’acquisition avant d’en attribuer la cause.

</details>

## 2. Deux images aussi lumineuses l’une que l’autre

La scène paraît délavée. Les pixels les plus sombres et les plus clairs valaient 10 et 110. Ils valent maintenant 50 et 70. [Quelle colonne va changer ?](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/contrast)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo contrast
```

<details>
<summary>Voir la réponse</summary>

La moyenne vaut 60 dans les deux cas. En revanche, le contraste passe de 50 à 10. Dans cet essai, le Dice reste à 1.

</details>

## 3. Avec un Dice parfait, peut-on encore avoir une fausse alerte ?

Vous avez un cas positif et un négatif. Le masque du premier reste parfait, mais une zone apparaît sur le second. [Où la verrez-vous dans le rapport ?](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/false-alarm)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo false-alarm
```

<details>
<summary>Voir la réponse</summary>

Oui. La région du seul cas positif est parfaitement segmentée aux deux périodes. Une zone apparaît aussi sur le cas négatif de la seconde période. `false_alarm` passe de 0 à 1, ce que le Dice des cas positifs ne montre pas.

</details>

## 4. Où est passée l’ancienne caméra ?

L’équipe a remplacé une caméra entre les deux séances. [Peut-on raccorder les deux lignes pour obtenir un historique plus long ?](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/replacement)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo replacement
```

<details>
<summary>Voir la réponse</summary>

Le site a toujours un score. Pourtant, `S/old` n’apparaît que dans la référence et `S/new` uniquement dans la période actuelle. Avant de conclure à une évolution, vérifiez l’inventaire et les alias.

</details>

## 5. Les fausses alertes ont-elles disparu ?

La première séance comptait un cas négatif. La suivante n’en compte aucun. [Que devrait afficher la dernière colonne ?](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/missing)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo missing
```

<details>
<summary>Voir la réponse</summary>

L’affichage `0->null` signifie qu’il manque des cas négatifs dans la seconde période. Il faudra en examiner pour savoir si la fréquence des fausses alertes a changé.

</details>

## 6. Trois images et deux personnes. La moyenne vaut-elle 40 ou 50 ?

Une personne a fourni deux images d’intensités 10 et 30, une autre une seule image à 80. [Comment éviter de donner deux voix à la première ?](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/weights)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo weights
```

<details>
<summary>Voir la réponse</summary>

La première personne a deux images d’intensités 10 et 30, prises sur deux appareils. La seconde en a une à 80. À poids égal par personne, la moyenne vaut (20 + 80) / 2 = 50. Une moyenne par image aurait donné 40.

</details>

## 7. Le masque couvre la mauvaise moitié

Seule une moitié de l’image est positive. [Un masque placé sur l’autre moitié fera-t-il mieux qu’un masque qui couvre toute l’image ?](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/disjoint)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo disjoint
```

<details>
<summary>Voir la réponse</summary>

La première prédiction couvre toute l’image alors que seule une moitié est positive. Son Dice vaut 2/3. La suivante couvre exactement la moitié attendue en surface, mais du mauvais côté. Le Dice tombe à 0 et `no_overlap` passe à 1.

</details>

## 8. Deux images différentes peuvent-elles sembler stables ?

Décalez ensemble la zone claire et son masque sans changer les valeurs des pixels. [Laquelle des cinq mesures va bouger ?](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/stable)

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo stable
```

<details>
<summary>Voir la réponse</summary>

Les deux moitiés se sont décalées. L’intensité reste à 60, le contraste à 20 et le Dice à 1. Ces mesures ne décrivent pas la position des pixels. Prenez aussi le temps de regarder les images.

</details>

## À vous de régler le seuil de relecture

Lancez les deux commandes séparément. A perd un point entier de Dice. La première commande accepte l’égalité et renvoie le code `0`. La seconde écrit son rapport puis renvoie le code `3` pour demander une relecture. Cherchez `review.outside_limits` dans la ligne de `S/A`. Les seuils servent uniquement à l’exercice.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap --json --max-dice-drop 1
```

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap --json --max-dice-drop 0
```

Retrouvez les [données fictives et leur génération](../../imaging/benchmarks/drift_demo.py).

Si vous modifiez un scénario, régénérez `docs/drift-data.js` depuis `imaging/` avec `uv run --locked --only-group demo python -m benchmarks.drift_lab`. Le test de `test_drift_demo.py` recalcule les données et les compare au fichier lu par le quiz.

[Essayer les défis du portail](first-visit.md) · [Utiliser vos manifestes locaux](knowledge.md) · [Revenir aux guides](README.md)
