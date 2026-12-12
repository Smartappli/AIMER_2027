# Dessiner un masque, segmenter une zone et compter des objets

[English](../image-annotation.md) · **Français** · [Nederlands](../nl/image-annotation.md) · [Deutsch](../de/image-annotation.md)

Un masque indique quels pixels appartiennent à la région qui vous intéresse. Un cadre de comptage situe un objet dans l’image. Vous pouvez dessiner les deux sur la même image. Connectez-vous à l’espace concerné et ouvrez **Annoter une image** sur le tableau de bord. Le propriétaire peut également y accéder depuis l’atelier d’imagerie.

**Relire un contour.** Réglez l’**Opacité du masque** de 0 à 100 % pour examiner les pixels sous le masque accepté. La proposition jaune et les cadres de comptage gardent leur visibilité. Chaque nouvelle image s’ouvre à 52 %. L’export PNG utilise toujours les pixels du masque. [Réglages des calques de labels dans napari](https://napari.org/stable/howtos/layers/labels.html#controls)

```mermaid
flowchart TD
    I["Ouvrir une image sur cet appareil"]
    I --> B["Tracer une zone au pinceau"]
    I --> S["Cliquer sur un point dans la zone"]
    S --> T["Régler la tolérance et examiner la proposition jaune"]
    T --> A["Accepter ou choisir un autre point"]
    A --> M["Relire et exporter le masque en PNG"]
    B --> M
    I --> C["Tracer un cadre par objet"]
    C --> Y["Exporter les cadres au format texte YOLO"]
```

## Comparer deux masques sur la même image

Ouvrez l’image et le masque de travail, dépliez **Comparer deux masques**, puis sélectionnez un second PNG opaque en niveaux de gris aux mêmes dimensions. Vérifiez que les masques proviennent de la même image et suivent la même orientation. La comparaison reprend le premier plan du masque tel qu’il serait exporté et les pixels de gris strictement positif du second masque. Elle compte les pixels de chaque premier plan, ceux qui sont communs et ceux qui appartiennent à un seul masque. Après une retouche, choisissez **Recalculer la comparaison**. Ouvrir une nouvelle image efface la comparaison.

Pour un masque 16 bits, appliquez la règle de premier plan dans sa profondeur d’origine et enregistrez un PNG 8 bits de valeurs 0 et 255 avant de l’ouvrir ou de le comparer. Une réduction à 8 bits avant binarisation peut arrondir de petites valeurs positives à zéro.

Le coefficient de Dice vaut deux fois le nombre de pixels communs divisé par la somme des effectifs des deux premiers plans. Pour deux masques de deux pixels chacun partageant un pixel, le Dice vaut 0,5. Si les deux masques sont vides, le dénominateur est nul et le résultat est affiché comme indéfini. Le Dice mesure le recouvrement sur cette grille. Pour interpréter un désaccord, examinez l’image source et la consigne d’annotation. L’affichage à trois décimales au maximum utilise <0,001 et >0,999 lorsque l’arrondi masquerait la différence avec zéro ou un. [ITK, LabelOverlapMeasuresImageFilter](https://docs.itk.org/projects/doxygen/en/stable/classitk_1_1LabelOverlapMeasuresImageFilter.html) · [Maier-Hein et al., Metrics Reloaded, 2024](https://pubmed.ncbi.nlm.nih.gov/38347141/)

Un Dice nul peut avoir deux explications. Un seul masque contient une région, ou les deux lecteurs ont tracé des régions sans pixel commun. Le message au-dessus des effectifs les distingue à partir des pixels, avant tout arrondi. Dans la mesure par lot, seul le second cas contribue pour zéro au recouvrement des paires où les deux lecteurs ont tracé une région.

## Mesurer l’accord entre deux lecteurs indépendants

Fixez le lot et les consignes avant la première lecture. Confiez les mêmes images aux deux lecteurs, sans leur donner accès aux tracés de l’autre. Documentez leur expérience, les aides utilisées et la règle d’arbitrage. Conservez les deux originaux. Dans un dossier privé hors du dépôt, créez `readings.json` avec une entrée par cas prévu. Gardez le même pseudonyme pour les examens d’une personne. Utilisez `"independent": true` uniquement si les deux lectures ont été effectuées séparément.

```json
{"readers":{"a":"R1","b":"R2"},"independent":true,"cases":[{"patient":"P1","image":"image.png","a":"a.png","b":"b.png"}]}
```

Exécutez ces commandes depuis la racine du dépôt. Remplacez `/private/study` par ce dossier privé. Les chemins des images et des masques sont relatifs au dossier du manifeste. Choisissez un nouveau nom de rapport pour préserver un résultat antérieur.

```sh
cd imaging
uv run --locked --no-dev python -m workshop_ml.reader_agreement "/private/study/readings.json" > "/private/study/agreement.json"
```

Les masques doivent suivre la grille de l’image, avec des valeurs 0/1 ou 0/255. Un masque vide signifie que le lecteur a constaté l’absence de cible. Utilisez `null` pour une lecture manquante. Le rapport dénombre les paires incomplètes à part. Il compare la présence de la cible sur chaque paire complète et calcule le Dice moyen par patient pour les paires où les deux lecteurs ont tracé une région. Ajoutez `--by-case` pour retrouver les cas à relire dans l’ordre du manifeste. Gardez les fichiers sur le site. [Méthode et limites](../plans/validation-scientifique.fr.md#accord-entre-deux-lecteurs)

## Exercice avec trois objets fictifs

1. Choisissez **Essayer un exemple**. Vous voyez trois disques clairs au centre plus sombre sur un fond foncé. L’image mesure 192 × 128 pixels. Décidez avant de tracer si le centre fait partie de l’objet et appliquez la même règle aux trois disques.
2. Sélectionnez **Sélectionner une zone continue**. Cliquez dans l’anneau clair du premier disque. À **0**, seuls les pixels reliés ayant exactement la luminosité du point choisi sont proposés. À **255**, toute l’image est proposée. Essayez les deux valeurs, puis choisissez celle qui suit le contour. Le nombre affiché indique l’aire proposée en pixels.
3. Acceptez la proposition jaune. La zone ajoutée au masque apparaît en turquoise. Complétez un centre oublié au pinceau ou avec un second point. Si la sélection déborde, abandonnez-la ou réduisez la tolérance avant de l’accepter. La gomme et **Annuler la dernière modification** permettent de corriger une zone acceptée.
4. Passez aux cadres et dessinez un rectangle ajusté autour de chaque disque. Le compteur doit afficher **3**. Chaque cadre représente un objet, même s’il chevauche un autre cadre. Un masque binaire seul ne distingue pas deux objets qui se touchent.
5. Exportez l’image d’exemple, le masque et les cadres. Enregistrez l’original sous `images/sample.png`, le masque sous `masks/sample.png` et les cadres sous `labels/sample.txt`. Rouvrez l’original et chargez le masque exporté. Ses contours doivent coïncider avec les mêmes disques.

## Utiliser vos propres images

L’éditeur ouvre les PNG fixes mesurant au plus 4096 pixels par côté, dans la limite de 80 Mio par fichier. Un masque importé doit être opaque, en niveaux de gris et aux mêmes dimensions. Le masque exporté conserve la résolution de l’original, avec le fond en noir (0) et la zone en blanc (255). Le travail se fait dans le navigateur. Fermer l’onglet termine la session. Choisissez un dossier autorisé par votre établissement et vérifiez la destination des téléchargements avant d’exporter.

Sur un poste autorisé, un opérateur peut convertir une coupe DICOM ou un TIFF pris en charge en PNG. Exécutez cette commande depuis la racine du dépôt. Pour un volume NIfTI, `--plane 3` désigne la quatrième coupe. Choisissez un nouveau nom de fichier et un dossier privé autorisé.

```sh
cd imaging
uv run --locked python -m workshop_ml.annotation_image /private/slice.dcm /private/slice.png
```

La conversion conserve la grille de la coupe et produit un aperçu RVB 8 bits. Pour les intensités de plus grande profondeur, l’atelier ajuste l’échelle selon les percentiles. L’espacement physique, la géométrie du volume et les intensités d’origine restent dans la source. Notez la source, la coupe et le fenêtrage de l’étude. Repérez les textes inscrits dans les pixels avant tout partage. Utilisez la paire de PNG pour un entraînement 2D.

## Comment interpréter une annotation

Le masque conserve les pixels de chaque trait quand vous changez d’outil ou annulez un trait ultérieur. Au bord du pinceau et de la gomme, un pixel peut être partiellement couvert. L’éditeur redessine le point initial puis chaque segment du geste dans le même ordre pour reproduire cette couverture. [W3C, composition des pixels](https://www.w3.org/TR/compositing-1/#porterduffcompositingoperators)

- **Pinceau ou zone continue ?** Préférez le pinceau pour un contour irrégulier ou deux tissus voisins de luminosité semblable. L’outil assisté compare la luminosité de chaque pixel à celle du point choisi et suit les voisins de haut, bas, gauche et droite. Le résultat dépend du point choisi, des intensités du PNG source et de la tolérance. Relisez le contour avant de l’utiliser comme annotation d’entraînement.
- **Souris ou écran tactile.** Choisissez **Encadrer un objet en cliquant ou en touchant deux coins**. Cliquez ou touchez le premier coin puis le coin opposé. Pour recommencer après le premier coin, annulez le cadre ou appuyez sur Échap.
- **Au clavier**, appuyez sur Tab jusqu’à sélectionner l’image. Déplacez-vous d’un pixel avec les flèches et appuyez sur Espace pour peindre, effacer ou choisir un point. Pour tracer un cadre, utilisez Espace sur le premier coin, puis sur le coin opposé.
- **Format de comptage** — chaque ligne YOLO contient `class x_center y_center width height`, avec des coordonnées relatives aux dimensions de l’image. Tous les cadres utilisent la classe `0`. Un fichier vide correspond à zéro objet annoté. Déclarez cette classe dans le jeu de données et séparez images, masques et cadres. [Préparer un jeu d’entraînement](federation.md) · [Évaluer un résultat](model-validation.md)

## Reprendre une annotation de comptage

Ouvrez la même image PNG, puis choisissez **Ouvrir des cadres de comptage YOLO** et son fichier de libellés (8 Mio maximum). Chaque ligne valide correspond à un cadre sur l’image courante. Vérifiez ensemble l’image et le nom du fichier, car le texte ne contient aucun identifiant d’image. L’import remplace tous les cadres en une modification annulable et conserve le masque. Un fichier vide efface les cadres. Si une ligne est invalide, l’éditeur indique son numéro et conserve les cadres existants.

Les coordonnées suivent le format de détection Ultralytics. L’éditeur utilise la classe de comptage unique `0` et conserve les coordonnées normalisées des cadres importés lors d’un nouvel export. [Format des jeux de détection Ultralytics](https://docs.ultralytics.com/datasets/detect/#ultralytics-yolo-format)

## Corriger un cadre de comptage

Saisissez le numéro du cadre dans l’ordre d’export, à partir de 1. Le cadre sélectionné apparaît en pointillés noirs et blancs au-dessus des cadres qui le chevauchent. Choisissez **Supprimer le cadre sélectionné** pour retirer cette ligne. **Annuler la dernière modification** la rétablit à sa position initiale. Les autres cadres conservent leurs coordonnées et leur ordre. Le masque se corrige séparément. CVAT propose aussi de supprimer un objet depuis son panneau latéral. [Panneau des objets de CVAT](https://docs.cvat.ai/docs/annotation/annotation-editor/objects-sidebar/)
