# Travaux pratiques d’imagerie 9 à 16

[English](../more-labs.md) · **Français** · [Nederlands](../nl/more-labs.md) · [Deutsch](../de/more-labs.md)

Commencez par le TP de votre choix ou revenez aux [TP 1 à 8](drift-lab.md). Pour travailler hors ligne, ouvrez `docs/drift-lab.html` dans votre copie du projet avec JavaScript activé. Modifiez un réglage, observez les résultats puis cliquez sur **Vérifier**. Vous pouvez déplier la solution à tout moment. La consulter ne valide pas le TP. Avant de recharger la page, cliquez sur **Télécharger mon carnet** pour conserver les TP validés des quatre séries au format Markdown.

[TP 17 à 24](advanced-labs.md) · [TP 25 à 32](audit-labs.md) · Saurez-vous retrouver le manchot sans écrire son nom ?

Le navigateur affiche des résultats calculés à l’avance. Pour les reproduire à partir des données fournies, lancez la commande de chaque TP depuis le dossier `imaging/`. Au premier lancement, `uv` peut télécharger des dépendances.

## 9. Quel plan contient le plus de pixels clairs ?

[Parcourez les trois plans de la série de microscopie `cells3d`](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/planes). Les plans 0, 1 et 2 correspondent aux profondeurs 22, 34 et 46 de la série d’origine. Tous utilisent la même échelle de gris. Choisissez celui qui compte le plus de pixels d’intensité supérieure ou égale à 128.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals planes
```

<details>
<summary>Voir la solution</summary>

Choisissez le **plan 1**. À la profondeur 34, 21 734 pixels atteignent ou dépassent le seuil. Passez au plan 2, puis au plan 0. Vous en trouverez respectivement 8 547 et 7 057. Quelques points très lumineux peuvent détourner le regard d’une zone claire plus étendue.

</details>

## 10. Garder le centre de la galaxie dans une seule tuile

[Modifiez le découpage de la galaxie IC 1776 photographiée par Hubble](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/tiles). Une tuile entière mesure 704 pixels de côté. Parmi les recouvrements proposés, trouvez le plus petit qui permet à une seule tuile de contenir tout le rectangle marqué. Suivez son bord gauche, à la colonne 608.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals tiles
```

<details>
<summary>Voir la solution</summary>

Choisissez **96 pixels**. La deuxième tuile commence à la colonne 704 − 96 = 608. Elle couvre toutes les colonnes du rectangle, de 608 à 831, et toutes ses lignes, de 272 à 511. Essayez 48 pixels. La deuxième tuile commence alors à 656 et laisse de côté le bord gauche du rectangle.

</details>

## 11. Jusqu’où peut-on décaler le cadre de la tasse ?

[Décalez le cadre vers la droite sur la photo `coffee` de Rachel Michetti](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/boxes). L’IoU rapporte la surface commune aux deux cadres à la surface totale qu’ils couvrent. Cherchez le plus grand décalage qui donne une IoU supérieure ou égale à 0,50 et strictement inférieure à 0,75.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals boxes
```

<details>
<summary>Voir la solution</summary>

Décalez le cadre de **80 pixels**. Les deux cadres ont la même hauteur. Il suffit donc de diviser la largeur commune de 160 pixels par la largeur totale de 320 pixels. L’IoU vaut exactement 0,50. Passez à 90 pixels. Le détecteur simulé compte toujours une tasse, mais le cadre ne satisfait plus aucun des deux seuils.

</details>

## 12. Repérer l’unique désaccord entre deux lectures

[Examinez les 16 tuiles de la silhouette `horse` d’Andreas Preuss](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/agreement). La règle A classe une tuile comme positive dès que 20 % de ses pixels sont noirs. Réglez le seuil de B pour que les deux lectures simulées divergent sur une seule tuile. Comptez les tuiles de gauche à droite, ligne par ligne.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals agreement
```

<details>
<summary>Voir la solution</summary>

Réglez **B sur 30 %**. La tuile 10 contient environ 28,7 % de pixels noirs. Seule la règle A la classe comme positive. Les lectures concordent dans 15 cas sur 16. Essayez ensuite 10 % puis 60 %. À 10 %, B compte quatre tuiles positives de plus qu’A. À 60 %, elle en compte quatre de moins.

</details>

## 13. Toutes les images ont une étiquette. Manque-t-il une classe ?

[Complétez la sélection tirée du jeu Image Segmentation de l’UCI](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/coverage). Chaque carré reprend la couleur moyenne d’une région de 3 × 3 pixels. Pour l’exercice, nous avons masqué une étiquette et retiré un exemple. Faites en sorte que chaque image porte une étiquette et que les sept classes soient représentées.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals coverage
```

<details>
<summary>Voir la solution</summary>

**Rétablissez l’étiquette `window` et ajoutez l’exemple `grass`**. Les sept images portent alors chacune une étiquette différente. Retirez seulement `grass`. Les six images restantes sont toutes étiquetées, mais la classe « herbe » a disparu.

</details>

## 14. Donner le même poids à deux sites

[Retirez une île du jeu Palmer Penguins](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/federated). Chaque île représente un site simulé. Biscoe compte 168 observations, Dream 124 et Torgersen 52. Donnez à chacun des deux sites restants 50 % du poids total. Observez ce qui change quand vous activez le plafonnement.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals federated
```

<details>
<summary>Voir la solution</summary>

**Retirez le site de votre choix et activez le plafonnement**. Sans Biscoe, le poids de Dream est limité aux 52 observations de Torgersen. Les deux sites ont donc chacun un poids de 52, sans perte d’observations. Retirez plutôt Torgersen. Biscoe et Dream ont alors chacun un poids de 124.

</details>

## 15. Quand deux alertes suffisent-elles pour une mise en quarantaine ?

[Réglez la tolérance et le quorum](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/quorum). Dans le jeu Beijing Multi-Site Air Quality de l’UCI, trois stations relèvent 3, 6 et 9 µg/m³ de particules fines à la même heure. La prédiction simulée vaut 4 partout. Une station donne l’alerte si l’erreur absolue dépasse la tolérance. Entre 0 et 5, trouvez la plus grande tolérance entière qui produit exactement deux alertes. Choisissez le quorum qui suffit alors à déclencher la mise en quarantaine.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals quorum
```

<details>
<summary>Voir la solution</summary>

Réglez la **tolérance sur 1** et le **quorum sur 2**. À Changping, l’erreur de 1 est admise. À Gucheng et Dongsi, les erreurs de 2 et 5 déclenchent les deux alertes requises. Portez la tolérance à 2. Seule Dongsi donne encore l’alerte. Ces réglages servent uniquement au vote simulé.

</details>

## 16. Composer une requête publique

[Choisissez trois termes anglais pour décrire la segmentation des noyaux](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/topic) sur l’image de microscopie de David Root, diffusée par CellProfiler et reprise sous le nom `human_mitosis` dans scikit-image. Comparez votre sélection locale à la requête publique. La vérification se fait hors ligne. Ni l’image ni les mots ne sont envoyés.

```sh
uv run --locked --only-group demo python -m benchmarks.practicals topic
```

<details>
<summary>Voir la solution</summary>

Cochez **`microscopy`**, **`nuclei`** et **`segmentation`**. Décochez le code fictif **`ALPHA_17`**. La requête publique devient `microscopy nuclei segmentation`. Cochez de nouveau le code. Les quatre termes apparaissent dans la sélection locale, mais un seul mot absent du vocabulaire public suffit à bloquer toute la requête.

</details>

## Sources, licences et préparation des exemples

[TP 9 et 10 · Microscopie et galaxie](../practical-data/views/SOURCES.txt) · [TP 11 et 12 · Tasse et silhouette](../practical-data/review/SOURCES.txt) · [TP 13 et 14 · Couleurs et manchots](../practical-data/partitions/SOURCES.txt) · [TP 15 et 16 · Stations de mesure et noyaux](../practical-data/decisions/SOURCES.txt)
