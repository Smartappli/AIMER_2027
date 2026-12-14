# Travaux pratiques d’imagerie 1 à 8

[English](../drift-lab.md) · **Français** · [Nederlands](../nl/drift-lab.md) · [Deutsch](../de/drift-lab.md)

[Ouvrez les 32 travaux pratiques](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/swap) ou, pour travailler hors ligne, ouvrez `docs/drift-lab.html` dans votre copie du projet. Activez JavaScript, essayez un réglage puis cliquez sur **Vérifier**. Vous pouvez changer de langue sans perdre votre travail. Téléchargez le carnet des TP terminés au format Markdown avant de recharger la page, car le rechargement efface vos réponses.

Vous pouvez commencer par le TP de votre choix. [Comparez trois coupes d’une image de microscopie](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/planes) ou consultez le [guide des TP 9 à 16](more-labs.md). Les quatre séries partagent le même carnet. [TP 17 à 24](advanced-labs.md) · [TP 25 à 32](audit-labs.md)

Le navigateur utilise des résultats calculés à l’avance. Vous pouvez aussi lancer les commandes ci-dessous depuis `imaging/` avec `uv`. Le premier lancement peut télécharger des dépendances. `drift_demo` compare des images et des masques de synthèse. Pour les TP 3, 7 et 8, `practicals` utilise des [exemples et annotations publics](../practical-data/SOURCES.txt). Les détections, les décalages et les doublons sont simulés. Vous pouvez travailler sans données de patients, sans modèle entraîné et sans compte hospitalier.

Lisez les flèches de la période de référence vers la période actuelle. `S/*` désigne le site entier, `S/A` et `S/B` ses deux caméras. Le coefficient de Dice mesure le recouvrement des masques. Sur une image positive, il vaut 1 quand ils coïncident et 0 quand ils ne se recouvrent pas.

## 1. Quelle caméra faut-il vérifier ?

Le Dice du site reste à 0,5. Comparez le site aux caméras A et B. Sélectionnez celle qui perd un point entier de Dice et réglez la baisse autorisée pour qu’elle seule déclenche une demande de relecture.

| Appareil | Intensité | Dice |
| --- | --- | --- |
| S/* | 50 → 50 | 0,5 → 0,5 |
| S/A | 30 → 70 | 1 → 0 |
| S/B | 70 → 30 | 0 → 1 |

> **Pour aller plus loin**
>
> Fixez la limite à 1. Suffit-il de l’atteindre pour déclencher une relecture ?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap
```

<details>
<summary>Voir la solution</summary>

Sélectionnez A et autorisez une baisse strictement inférieure à 1. Le Dice d’A passe de 1 à 0 et celui de B de 0 à 1. Les deux variations se compensent dans la moyenne du site. Une limite de 1 autorise la baisse entière.

</details>

## 2. Rétablir le contraste

[Réglez l’intensité de chaque moitié de l’image](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/contrast) pour obtenir une moyenne de 60 et un contraste de 50. Observez la moyenne quand vous augmentez une valeur et diminuez l’autre d’autant.

> **Pour aller plus loin**
>
> Essayez 50 et 70. Comparez l’image à la référence.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo contrast
```

<details>
<summary>Voir la solution</summary>

Réglez la moitié sombre sur 10 et la moitié claire sur 110. Les deux valeurs sont à 50 unités de la moyenne. Avec 50 et 70, la moyenne reste à 60 et le contraste tombe à 10.

</details>

## 3. Un total juste avec des erreurs de détection ?

[Examinez l’image de microscopie de BBBC039](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/false-alarm). Un détecteur simulé encadre les noyaux. Essayez les seuils de confiance de 0,4, 0,6 et 0,8. Une case permet d’exclure un artefact confirmé. Retrouvez les 12 noyaux annotés sans cadre superflu.

> **Pour aller plus loin**
>
> À 0,6, gardez l’artefact. Comparez les cadres en trait plein aux annotations en pointillés, notamment sur les deux noyaux en bas à gauche.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo false-alarm
uv run --locked --only-group demo python -m benchmarks.practicals nuclei
```

<details>
<summary>Voir la solution</summary>

Choisissez 0,4 et excluez l’artefact. Le dernier noyau obtient 0,45 et la fausse détection 0,65. À 0,6, un oubli et un cadre en trop donnent encore un total de 12. L’exemple de synthèse de `drift_demo` mesure une autre erreur. Le taux `false_alarm` passe de 0 à 1 quand une zone apparaît sur une image négative.

</details>

## 4. Retrouver les identifiants des caméras

[Associez chaque identifiant à une période](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/replacement) en vous aidant des deux lignes du rapport. Gardez les historiques séparés.

> **Pour aller plus loin**
>
> Lisez uniquement la ligne du site. Permet-elle de savoir quel identifiant a disparu ?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo replacement
```

<details>
<summary>Voir la solution</summary>

Associez `S/old` à la référence et `S/new` à la période actuelle. Le site conserve un score aux deux périodes. Vérifiez l’inventaire et les alias avant de conclure au remplacement d’une caméra.

</details>

## 5. Construire un taux de fausses alertes

[Répartissez les images négatives](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/missing) entre les deux groupes, avec et sans fausse alerte. Visez quatre images négatives au total et un taux de fausses alertes de 25 %.

> **Pour aller plus loin**
>
> Mettez les deux nombres à zéro, puis ajoutez une image négative sans alerte.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo missing
```

<details>
<summary>Voir la solution</summary>

Comptez trois images négatives sans alerte et une avec alerte. Le taux vaut 1/4. Sans image négative, il est indéfini (`null`). Une seule image négative sans alerte donne 0 %. Le rapport de synthèse présente ces deux situations dans l’ordre inverse.

</details>

## 6. Donner le même poids à chaque personne

[Attribuez chacune des trois images à P1 ou à P2](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/weights). Il faut deux images pour P1 et une pour P2. Retrouvez une moyenne de 50 en donnant le même poids à chaque personne.

> **Pour aller plus loin**
>
> Attribuez l’image d’intensité 30 à P2. Quelle moyenne reste inchangée ?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo weights
```

<details>
<summary>Voir la solution</summary>

Attribuez 10 et 30 à P1 et 80 à P2. Les moyennes individuelles valent 20 et 80. Leur moyenne vaut 50. La moyenne par image reste à 40, quelle que soit la répartition.

</details>

## 7. Décaler des fissures et une zone de ciel

[Décalez ensemble les deux masques prédits vers la droite](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/disjoint) sur les fissures de NCCD-PF et le ciel de SkyFinder. Cherchez le plus petit décalage en pixels entiers qui fait passer le Dice des fissures sous 0,5 et maintient celui du ciel au-dessus de 0,95. Les pixels libérés à gauche prennent la valeur zéro. Ceux qui sortent à droite disparaissent.

> **Pour aller plus loin**
>
> Comparez un décalage d’un pixel puis de deux. Quelle zone perd le plus de recouvrement ?

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo disjoint
uv run --locked --only-group demo python -m benchmarks.practicals masks
```

<details>
<summary>Voir la solution</summary>

À deux pixels, le Dice vaut environ 0,365 pour les fines fissures et 0,996 pour la grande zone de ciel. À un pixel, les fissures atteignent encore 0,682. Dans l’exemple de synthèse, le masque couvre la mauvaise moitié de l’image et manque entièrement la cible. La valeur de `no_overlap` atteint 1.

</details>

## 8. Repérer une copie transformée

[Comparez quatre versions d’un 3 manuscrit](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/stable) à l’image d’entraînement du jeu de données de l’UCI. Choisissez d’abord la copie que seul le contrôle d’orientation signale. Sélectionnez ensuite le chiffre du jeu de test qui ne déclenche aucune des trois alertes.

> **Pour aller plus loin**
>
> Comparez la copie exacte `A.png` à `B.bmp`, la même image enregistrée dans un autre format. Observez les contrôles du fichier et des pixels.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo stable
uv run --locked --only-group demo python -m benchmarks.practicals digits
```

<details>
<summary>Voir la solution</summary>

Sélectionnez d’abord l’image en miroir `C.png`, puis `D.png`, le 3 manuscrit issu du jeu de test. Le changement de format modifie le fichier tout en préservant les pixels. Le miroir change leur position. Dans l’exemple de synthèse, la position change aussi alors que l’intensité, le contraste et le Dice restent stables.

</details>

## À vous de régler le seuil de relecture

Lancez les deux commandes séparément. A perd un point entier de Dice. La première commande accepte l’égalité et renvoie le code `0`. La seconde écrit son rapport puis renvoie le code `3` pour demander une relecture. Cherchez `review.outside_limits` dans la ligne de `S/A`. Les seuils servent uniquement à l’exercice.

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap --json --max-dice-drop 1
```

```sh
uv run --locked --only-group demo python -m benchmarks.drift_demo swap --json --max-dice-drop 0
```

Découvrez [comment le programme crée les images de synthèse](https://github.com/Smartappli/AIMER_2027/blob/main/imaging/benchmarks/drift_demo.py). Pour consulter le code hors ligne, ouvrez `imaging/benchmarks/drift_demo.py` dans votre copie du projet.

Si vous modifiez un scénario de synthèse, régénérez `docs/drift-data.js` depuis `imaging/` avec `uv run --locked --only-group demo python -m benchmarks.drift_lab`. Le test de `test_drift_demo.py` recalcule les données et les compare au fichier lu par le navigateur. Pour régénérer les exemples à partir des fichiers publics fournis, lancez `uv run --locked --only-group demo python -m benchmarks.practicals rebuild`.

[Essayer les défis du portail](first-visit.md) · [Utiliser vos manifestes locaux](knowledge.md) · [Revenir aux guides](README.md)
