# Utiliser l’atelier d’imagerie

## Administrer un établissement

Le domaine public sert l’administration. Créez d’abord un compte actif dans **Accounts**, puis ouvrez **Website → Établissements de santé → Ajouter**. Entrez le nom, le sous-domaine et le propriétaire. Un identifiant avec tirets donne un schéma avec des soulignements. Par exemple, `hopital-nord.localhost` correspond au schéma `hopital_nord`. Attribuez le même nom de schéma au jeton du worker. Un établissement dispose d’un seul domaine principal et peut avoir des alias. L’administration permet de transférer sa propriété ou de changer son domaine.

Le propriétaire se connecte sur le sous-domaine de l’hôpital. Il peut ajouter un compte existant, envoyer une invitation, la renvoyer, l’annuler ou retirer un membre. Un compte partagé entre deux établissements conserve des rôles et des sessions propres à chaque espace. Le catalogue est accessible aux membres. Les dépôts, les comptes rendus et la progression des calculs sont réservés au propriétaire. Le sélecteur de langue applique la préférence du navigateur à la session suivante.

## Créer un service ou une équipe

1. Connectez-vous avec le compte propriétaire sur le sous-domaine de l’hôpital, par exemple `alpha.localhost:8000`. Ajoutez le futur responsable aux membres de l’hôpital si nécessaire.
2. Dans **Services et équipes**, choisissez **Créer une équipe**, indiquez son nom et son sous-domaine, puis sélectionnez le responsable. Avec l’identifiant `radiologie`, le portail affiche le lien `radiologie.alpha.localhost:8000`. Un autre hôpital peut réutiliser cet identifiant.
3. Le responsable se connecte sur ce nouveau domaine. Son tableau de bord permet d’inviter ou de retirer les membres de l’équipe. L’**Atelier d’imagerie** lui permet de lancer les calculs, de suivre leur progression et de télécharger les résultats.

Le propriétaire de l’hôpital peut renommer une équipe et transférer sa responsabilité dans **Gérer l’équipe**. Les invitations, les sessions et les traitements appartiennent à l’espace où ils ont été créés. Une personne peut appartenir à plusieurs équipes. Les anciens traitements de l’hôpital restent sur son tableau de bord.

## Préparer des données

| Format | Unité de traitement | Annotation de segmentation |
| --- | --- | --- |
| PNG, TIFF simple | Image 2D | Un masque binaire aligné |
| DICOM `.dcm` | Coupe mono-image, niveaux de gris ou RGB | Un masque de la même taille en pixels |
| NIfTI `.nii` ou `.nii.gz` | Plan d’indice z, dans la grille native | Un volume de même forme et de même affine |
| Lame SVS ou TIFF pyramidal compatible OpenSlide | Tuile au niveau 0 | Masque aligné sur la grille de la lame |

Lisez les images DICOM par coupe. La chaîne applique le rééchelonnement de modalité et tient compte de MONOCHROME1. Les coupes multitrames et les codages compressés qui demandent un décodeur supplémentaire nécessitent une conversion préalable. Les intensités de recherche hors 8 bits sont ramenées en 8 bits par champ. Pour une tâche qui dépend d’une fenêtre physique précise, préparez cette fenêtre selon le protocole de l’étude. Le portail associe les fichiers par leur nom de base, par exemple `examen.dcm` et `examen.png`. Les valeurs positives du masque désignent le premier plan. Un lot accepte jusqu’à 64 cas.

## Entraîner un modèle

Ouvrez **Atelier d’imagerie → Entraînement de segmentation**. Sélectionnez les images, les masques, l’encodeur, le décodeur et le nombre d’époques. Le worker applique le redimensionnement commun, la normalisation de l’image et la conversion en tenseurs avec Albumentations. Il construit le réseau SMP avec un encodeur universel timm, apprend avec AdamW et la perte d’entropie croisée binaire, puis dépose le dictionnaire d’état au format safetensors. Les familles exécutables du formulaire sont testées séparément du catalogue bibliographique, qui couvre un ensemble plus large. [Encodeurs timm](https://huggingface.co/docs/timm/main/reference/models) · [Modèles SMP](https://smp.readthedocs.io/en/latest/models.html) · [Transformations conjointes](https://albumentations.ai/docs/3-basic-usage/semantic-segmentation/)

## Compter des objets

Le responsable du service installe un fichier local `count.pt` issu d’un entraînement annoté en boîtes ou en polygones. Les classes et les seuils font partie du protocole de l’équipe. Pour entraîner un détecteur sur site, préparez le fichier de données et les annotations au format Ultralytics, puis lancez par exemple la commande suivante dans l’environnement imagerie.

```sh
uv run --locked yolo detect train model=yolo11n.yaml data=/site/annotations/data.yaml pretrained=False
```

Avec des masques d’instances, utilisez `yolo segment train model=yolo11n-seg.yaml` avec les mêmes arguments et les annotations polygonales. Placez les poids retenus dans le montage privé du bon établissement. Dans le portail, sélectionnez **Comptage d’instances** et envoyez les images. Les résultats utilisent les classes du fichier de poids. [Détection et boîtes](https://docs.ultralytics.com/tasks/detect/) · [Segmentation d’instances](https://docs.ultralytics.com/tasks/segment/)

Le JSON indique le nombre par classe pour chaque champ ou coupe, y compris les zéros, les boîtes `[gauche, haut, droite, bas]` en pixels dans l’image d’origine, les scores, les seuils, les dimensions et l’empreinte SHA-256 des poids. Le numéro de cas suit l’ordre alphabétique des noms de base du lot, en commençant à 1. Les plans sont indexés à partir de 0. La fusion entre tuiles compare les prédictions de la même classe avec une IoU de boîtes ou de masques. Elle peut encore manquer des doublons tronqués à la bordure. Sur une pile, un objet peut apparaître dans plusieurs coupes. Le rapport conserve un résultat par coupe. Voir le [protocole d’évaluation](benchmark.md).

## Suivre les calculs et consulter les articles

L’atelier distingue le transfert, la file, l’exécution, la réussite et l’échec. La barre représente les lots d’apprentissage, les tuiles d’inférence ou les étapes de la ronde fédérée. Une tâche interrompue devient réattribuable à l’expiration de son bail de cinq minutes. La progression et le téléchargement dépendent du domaine et de la session du propriétaire.

Dans **Catalogue scientifique**, indiquez l’objectif, le format et éventuellement le nom d’une architecture. Le service construit un index SQLite FTS5 à partir des registres installés, des fiches officielles timm et des métadonnées arXiv archivées. Les relations distinguent un article d’architecture, une fiche de poids, une famille, la bibliographie d’un module et une méthode apparentée. Les variantes CSATv2 portent une référence de contexte aux méthodes fréquentielles. La publication originale vérifiée de MA-Net est chez IEEE. [CSATv2](https://huggingface.co/docs/timm/main/models/csatv2) · [MA-Net](https://ieeexplore.ieee.org/document/9201310)

La recherche fonctionne hors ligne avec le catalogue fourni. Un serveur Ollama privé configuré par `OLLAMA_URL` et `OLLAMA_MODEL` peut classer les candidats retrouvés et expliquer leur intérêt pour le protocole. Chaque explication affichée renvoie à au moins une des références de ce candidat. Il reçoit des noms, titres et descripteurs de tâche. Les liens publiés proviennent de l’index. Un choix de modèle exige ensuite une comparaison sur des patients distincts, idéalement dans un autre établissement. [Metrics Reloaded](https://doi.org/10.1038/s41592-023-02151-z)

Pour actualiser les références, exécutez depuis `imaging/` :

```sh
uv run --locked python tools/refresh_cards.py
uv run --locked python tools/refresh_papers.py
uv run --locked python -m atelier_ml.catalog
```
