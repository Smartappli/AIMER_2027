# Relire une annotation d’image

| Priorité | Difficulté observée dans l’éditeur | Critère de recette |
| --- | --- | --- |
| 1. Examiner un contour | Le masque accepté est superposé à l’image avec une opacité fixe de 52 %. | Régler l’opacité au clavier, retrouver les pixels de l’image à 0 % et vérifier que les pixels du masque exporté restent identiques. |
| 2. Corriger un cadre | Une importation YOLO remplace les cadres en un lot. Un objet mal délimité peut se trouver entre deux objets corrects. | Choisir le cadre par son numéro, le retirer puis annuler. Contrôler l’ordre et les coordonnées des lignes restantes, même lorsque deux cadres se superposent. |
| Prérequis au calcul du recouvrement, identifié en recette | Le pinceau dessinait chaque déplacement séparément. La reconstruction après un changement d’outil retraçait la ligne en une seule fois. Sur un tracé fin avec un retour en arrière, le nombre de pixels dépassant le seuil d’export pouvait changer. | Exporter un tracé avant et après un changement d’outil, puis après l’annulation d’une autre modification. Vérifier l’égalité des PNG pour le pinceau et la gomme. |
| 3. Comparer deux masques | Ouvrir un autre masque comme masque de travail remplace le premier. L’aire affichée par l’outil de région concerne seulement sa proposition courante. | Comparer deux masques sur la même grille, puis retrouver le masque et les cadres de départ à l’export. Deux masques de deux pixels avec un pixel commun doivent donner un Dice de 0,5. |

### Examiner le contour sur l’image source

Les éditeurs napari et 3D Slicer proposent un réglage d’opacité pour les annotations. Dans AIMER, seule l’opacité de la couche de segmentation acceptée doit varier. La proposition de région doit rester repérable avant son acceptation. La valeur de 52 % reprend l’affichage initial de l’éditeur. [napari, contrôles des calques de labels](https://napari.org/stable/howtos/layers/labels.html#controls) · [3D Slicer 5.12, réglages d’affichage des segmentations](https://slicer.readthedocs.io/en/v5.12.0/user_guide/modules/segmentations.html#panels-and-their-use)

### Retirer un objet précis

CVAT permet de supprimer un objet dans un jeu d’annotations existant. Les fichiers de détection YOLO représentent chaque objet par une ligne comportant la classe et quatre coordonnées normalisées. Un numéro dans l’ordre des cadres permet donc de sélectionner une occurrence, y compris si plusieurs rectangles ont les mêmes coordonnées. La suppression doit pouvoir être annulée indépendamment des autres modifications. [CVAT, édition des formes](https://docs.cvat.ai/docs/annotation/manual-annotation/shapes/shape-mode-basics/) · [Ultralytics, format de détection YOLO](https://docs.ultralytics.com/datasets/detect/#ultralytics-yolo-format)

### Mesurer le recouvrement sur une image

Pour deux ensembles de pixels de premier plan A et B, le Dice vaut deux fois le nombre de pixels communs divisé par la somme des deux effectifs. L’éditeur doit présenter les deux effectifs, l’intersection et les pixels propres à chaque masque pour que la valeur soit vérifiable. Avec deux masques vides, le dénominateur est nul et la valeur doit être signalée comme indéfinie. Le calcul porte sur les pixels d’une image. L’annotateur doit vérifier l’identité de l’image et sa grille, car des dimensions égales peuvent aussi correspondre à deux images différentes. Un score de recouvrement ne détermine pas quel contour est correct. [Taha et Hanbury, BMC Medical Imaging, définition du Dice et propriétés des métriques](https://link.springer.com/article/10.1186/s12880-015-0068-x) · [ITK, comparaison des labels par pixel](https://docs.itk.org/projects/doxygen/en/stable/classitk_1_1LabelOverlapMeasuresImageFilter.html)

Le PNG autorise des échantillons de 16 bits. L’éditeur utilise un tampon RGBA à 8 bits par composante pour examiner les masques. Dans Chrome, une faible valeur positive d’un masque 16 bits peut devenir zéro à la lecture. Le lecteur refuse donc ces masques et demande de les binariser à leur profondeur d’origine avant la conversion en PNG 8 bits. Cette règle concerne les masques de travail et de comparaison. [W3C, format PNG](https://www.w3.org/TR/png-3/#11IHDR) · [MDN, lecture des pixels du canevas](https://developer.mozilla.org/en-US/docs/Web/API/CanvasRenderingContext2D/getImageData)

### Relire une paire après deux lectures indépendantes

La [mesure sur un lot](validation-scientifique.fr.md#accord-entre-deux-lecteurs) distingue l’accord sur la présence du recouvrement entre deux tracés. L’éditeur conserve le Dice par image pour permettre de vérifier le calcul. Un même zéro peut signaler une absence de tracé dans un seul masque ou deux tracés disjoints. Dans le premier cas, vérifiez que les deux lecteurs ont bien terminé. Dans le second, commencez par contrôler la coupe et l’orientation.

Le [message de l’éditeur](../../website/static/website/annotate.js) dépend des nombres entiers de pixels, avant l’arrondi du Dice. Il signale aussi les masques tous deux vides, les recouvrements partiels et les tracés identiques. Il disparaît avec les chiffres périmés en cas de retouche. Le [test dans Chrome](../../tools/browser_queue.py) vérifie notamment qu’un unique pixel commun reste signalé même lorsque le Dice est inférieur à 0,001.

Les quatre versions du [guide d’annotation](../fr/image-annotation.md) accompagnent les commandes de l’éditeur. Les essais utilisent des images synthétiques pour vérifier le calcul, la conservation des données et la manipulation au clavier.
