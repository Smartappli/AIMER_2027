<a id="imaging-workshop-guide"></a>

# Guide de l'atelier sur l'imagerie

[English](../workshop.md) · **Français** · [Nederlands](../nl/workshop.md) · [Deutsch](../de/workshop.md)

<a id="institutions-departments-and-teams"></a>

## Institutions, départements et équipes

Sur le domaine public, créez un compte actif dans **Comptes**, puis ouvrez **Site Web → Institutions → Ajouter**. Choisissez **Hospital**, **Centre de recherche** ou **Université** et entrez son nom, sous-domaine et propriétaire. Une limace telle que `north-hospital` crée l'hôte `north-hospital.localhost` et le schéma `north_hospital`. Utilisez le nom du schéma pour le jeton travailleur. L'administrateur central peut modifier le type d'établissement plus tard. Ses équipes héritent de ce changement et conservent leurs domaines, leurs membres et leurs études. Les établissements existants commencent par des hôpitaux.

Les propriétaires se connectent sur leur sous-domaine de l'institution. Ils peuvent ajouter des comptes existants, envoyer, renvoyer et annuler des invitations, ou supprimer des membres. Une personne appartenant à plusieurs institutions a des permissions et des sessions distinctes dans chacune d'elles. Les membres peuvent consulter le catalogue scientifique. La soumission des emplois, l'avancement, les téléchargements et la gestion des études nécessitent le compte propriétaire de l'espace de travail actuel.

1. Connectez-vous comme propriétaire de `alpha.localhost:8000`. Ajouter le futur propriétaire de l'équipe à l'établissement si nécessaire.
2. Sélectionnez **Créez une équipe** dans la section des départements cliniques, laboratoires ou facultés du tableau de bord. Une limace de `radiology` produit `radiology.alpha.localhost:8000`. Une autre institution peut utiliser la même limace.
3. Connectez-vous sur le domaine de l'équipe pour gérer ses membres et les emplois d'imagerie. Le propriétaire de l'établissement peut renommer l'équipe ou transférer la propriété. Les emplois existants restent dans l'espace de travail qui les a soumis.

<a id="prepare-images-and-annotations"></a>

## Préparer des images et des annotations

| Format | Unité de traitement | Étiquette de segmentation binaire |
| --- | --- | --- |
| PNG plat TIFF | Image 2D | Masque binaire aligné |
| DICOM `.dcm` | Cadre à une seule échelle de gris ou RGB | Masque avec les mêmes dimensions de pixel |
| NIfTI `.nii` ou `.nii.gz` | Tranche de grille native le long de l'axe z | Volume avec la forme et l'affine correspondantes |
| Compatible avec les diapositives ouvertes SVS ou pyramidale TIFF | Tuiles de niveau zéro | Masque aligné sur la grille de diapositives |

DICOM Le décodage applique la modalité récalcitrante et les honneurs MONOCHROME1. Convertir des fichiers multi-images ou des encodages compressés non pris en charge avant le téléchargement. Les intensités en dehors de la plage 8-bit sont écalées par champ. Pour les études qui dépendent d'une fenêtre physique particulière, appliquer le protocole de fenêtre d'étude en premier. Correspond à des images et masques par tige de nom de fichier, tels que `scan.dcm` et `scan.png`. Les valeurs positives du masque représentent le premier plan. Chaque téléchargement accepte jusqu'à 64 cas.

<a id="train-a-segmentation-model"></a>

## Former un modèle de segmentation

Dans **Atelier d'imagerie**, sélectionnez la formation de segmentation, les images, les masques, l'encodeur, le décodeur et le compte d'époque. Albumentations applique la même transformation spatiale à l'image et au masque et normalise l'image. SMP construit le réseau avec un encodeur timm. La formation utilise AdamW et l'entropie binaire croisée avec des logits. Téléchargez le dictionnaire d'état formé au format safetensors. Le formulaire offre les architectures de formation testées. Le catalogue scientifique couvre d'autres candidats [encodeurs timm](https://huggingface.co/docs/timm/main/reference/models) · [Modèles SMP](https://smp.readthedocs.io/en/latest/models.html) · [Transformations conjointes](https://albumentations.ai/docs/3-basic-usage/semantic-segmentation/)

<a id="train-and-use-an-instance-counter"></a>

## Trainer et utiliser un compteur d'instances

Un opérateur de site fournit un détecteur local de confiance `count.pt` ou segmenteur d'instance. Enregistrez les classes, le seuil de confiance, les paramètres des tuiles et le protocole d'évaluation. Vous pouvez former un détecteur de départ local avec Ultralytics.

```sh
uv run --locked yolo detect train model=yolo11n.yaml data=/site/annotations/data.yaml pretrained=False
```

Par exemple masques, utiliser `yolo segment train model=yolo11n-seg.yaml` et annotations polygonales. Montez le poste de contrôle sélectionné dans le bon hôpital. Pour l'affiner à travers le portail, choisissez **Train computing model** et le nom de son ensemble de données locales annoté. Les modèles de segmentation et de comptage complétés peuvent être partagés par l'intermédiaire d'un [étude interhospitalière](federation.md).

Pour l'inférence, choisissez **Dénombrement d'instance** et téléchargez des images. Le travailleur tuile de grandes images, cartographie les prédictions dans le système de coordonnées d'origine et supprime les duplications dans les tuiles recoupantes. Le JSON résultat enregistre le hachage, les seuils, le comptage par image et par avion, la classe, la confiance et les coordonnées. Examiner les faux positifs et les objets manqués en utilisant des annotations indépendantes. [Référence de comptage](benchmark.md)

<a id="follow-a-job"></a>

## Suivre un emploi

Le propriétaire peut suivre les progrès et télécharger un résultat final de l'atelier sur le même sous-domaine. Un travailleur renouvelle son bail pendant le calcul. Après un bail expiré, l'emploi peut être réclamé à nouveau avec une nouvelle clé de tentative et de sortie. Dans une étude interhospitalière, chaque propriétaire peut également voir les sites participants et leurs progrès.

L'affichage de progression comprend le temps écoulé, CPU, le pic RAM, le stockage des rayures et les transferts de réseau mesurés lorsque le travailleur les signale. Ouvrir l'activité **Espace de travail** sur le tableau de bord pour l'historique paginé, propriétaire-seulement des actions utilisateur dans cet espace de travail. Il comprend des signatures réussies, des signatures et des refus d'autorisation pour les utilisateurs identifiés [Définitions des mesures et portée de la revue](observabilite.md#worker-resources-and-network-traffic).

<a id="search-the-scientific-catalogue"></a>

## Recherche dans le catalogue scientifique

Dans le conseiller scientifique, chaque membre peut choisir un avatar médical pour son propre espace de travail, écouter la réponse ou continuer dans le texte. [Choisissez un guide et utilisez la lecture vocale](scientific-avatars.md)

Sélectionnez la tâche, le format d'image et l'architecture optionnelle. Un catalogue hybride PostgreSQL et Qdrant relie les entrées installées timm/SMP avec des cartes modèles officielles, de la documentation et des publications archivées. Les liens identifient les papiers d'architecture, les cartes de poids, les familles de modèles, les bibliographies de modules et les méthodes connexes. CSATv2 a une référence contextuelle aux méthodes de fréquence. L'original vérifié MA-Net est publié par IEEE. [CSATv2](https://huggingface.co/docs/timm/main/models/csatv2) · [MA-Net](https://ieeexplore.ieee.org/document/9201310)

Pour une première recherche, choisissez **Segmentation**, laissez l'architecture vide et entrez `polyp segmentation` dans **Mots-clés de recherche publique**. Ouvrir une carte d'étude et suivre un passage à sa page PDF citée. Les sections arXiv et PubMed montrent les découvertes actuelles. Une citation de catalogue correspondante désigne le fournisseur qui l'a également trouvée. Lorsque configuré, un serveur privé Ollama peut classer les candidats en utilisant la citation IDs vérifiée par le service. Évaluer les modèles présélectionnés sur des patients séparés et, si possible, sur des données d'un autre hôpital [Statut de recherche et importation d'Athéna](knowledge.md#verify-a-running-search) · [Corpus et traçage](observabilite.md) · [Métriques rechargés](https://doi.org/10.1038/s41592-023-02151-z)

Actualiser les références publiques de `imaging/`.

```sh
uv run --locked python tools/refresh_cards.py
uv run --locked --extra rag python tools/refresh_literature.py
uv run --locked --extra rag python -m workshop_ml.catalog
```

[Annoter un exemple et segmenter une zone](image-annotation.md).
