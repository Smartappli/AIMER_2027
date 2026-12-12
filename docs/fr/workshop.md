<a id="imaging-workshop-guide"></a>

# Guide de l’atelier d’imagerie

[English](../workshop.md) · **Français** · [Nederlands](../nl/workshop.md) · [Deutsch](../de/workshop.md)

<a id="institutions-departments-and-teams"></a>

## Établissements, services et équipes

Dans l’administration du domaine public, créez un compte actif dans **Comptes**, puis ouvrez **Site Web → Institutions → Ajouter**. Sélectionnez **Hôpital**, **Centre de recherche** ou **Université** et renseignez le nom, le sous-domaine et le propriétaire. Par exemple, `north-hospital` donne l’hôte `north-hospital.localhost` et le schéma `north_hospital`. Utilisez le nom du schéma pour configurer le jeton du nœud de calcul. L’administrateur central peut ensuite modifier le type de l’établissement. Ses équipes héritent de ce changement et conservent leurs domaines, membres et études. Les établissements existants sont initialement classés comme hôpitaux.

Les propriétaires se connectent sur le sous-domaine de leur établissement. Ils peuvent ajouter des comptes existants, envoyer, renouveler ou annuler une invitation et retirer un membre. Une personne rattachée à plusieurs établissements dispose de droits et d’une session propres à chacun. Les membres ont accès au catalogue scientifique. Seul le propriétaire de l’espace peut y soumettre des tâches, en suivre la progression, télécharger les résultats et gérer les études.

1. Connectez-vous en tant que propriétaire de `alpha.localhost:8000`. Si nécessaire, ajoutez à l’établissement la personne qui sera propriétaire de l’équipe.
2. Choisissez **Créer une équipe** dans la rubrique des services cliniques, laboratoires ou facultés du tableau de bord. L’identifiant `radiology` donne l’adresse `radiology.alpha.localhost:8000`. Un autre établissement peut employer le même identifiant.
3. Ouvrez le domaine de l’équipe pour gérer ses membres et ses tâches d’imagerie. Le propriétaire de l’établissement peut renommer l’équipe ou en transférer la propriété. Les tâches existantes restent dans l’espace qui les a soumises.

<a id="prepare-images-and-annotations"></a>

## Préparer des images et des annotations

| Format | Unité de traitement | Étiquette de segmentation binaire |
| --- | --- | --- |
| PNG ou TIFF non pyramidal | Image 2D | Masque binaire aligné |
| DICOM `.dcm` | Image unique en niveaux de gris ou en RVB | Masque de mêmes dimensions en pixels |
| NIfTI `.nii` ou `.nii.gz` | Coupe suivant l’axe z sur la grille d’origine | Volume de mêmes dimensions avec la même transformation affine |
| SVS ou TIFF pyramidal compatible avec OpenSlide | Tuile du niveau zéro | Masque aligné sur la grille de la lame |

Le décodage DICOM applique la remise à l’échelle de la modalité et tient compte de `MONOCHROME1`. Avant le dépôt, convertissez les fichiers multitrames et les compressions non prises en charge. Les intensités hors de la plage de 8 bits sont remises à l’échelle par champ. Si l’étude exige une fenêtre physique précise, appliquez son protocole de fenêtrage au préalable. Associez chaque image à son masque en utilisant le même nom de base, par exemple `scan.dcm` et `scan.png`. Les valeurs positives du masque désignent le premier plan. Chaque dépôt accepte jusqu’à 64 cas.

<a id="train-a-segmentation-model"></a>

## Entraîner un modèle de segmentation

Choisissez le traitement avant de renseigner ses paramètres. Chaque lien ouvre le formulaire correspondant, utilisable au clavier et avec JavaScript désactivé. La segmentation demande des paires image–masque. Le comptage accepte des images ou une source Orthanc si elle est activée. L’entraînement du détecteur local demande le nom du jeu enregistré. L’entraînement fédéré utilise les données locales de l’étude. Après un refus, lisez le message au-dessus des champs, corrigez les réglages affichés et sélectionnez à nouveau les fichiers nécessaires. Les consignes auprès des champs et les indications de correction suivent les recommandations de la WAI du W3C. [Consignes de formulaire](https://www.w3.org/WAI/tutorials/forms/instructions/) · [Notifications aux utilisateurs](https://www.w3.org/WAI/tutorials/forms/notifications/)

Dans **Atelier d’imagerie**, choisissez l’entraînement de segmentation, les images, les masques, l’encodeur, le décodeur et le nombre d’époques. Albumentations applique la même transformation spatiale à l’image et au masque, puis normalise l’image. SMP construit le réseau à partir d’un encodeur timm. L’entraînement utilise AdamW et l’entropie croisée binaire sur les logits. Téléchargez les paramètres entraînés au format safetensors. Le formulaire propose les architectures déjà testées. Le catalogue scientifique présente d’autres candidats. [Encodeurs timm](https://huggingface.co/docs/timm/main/reference/models) · [Modèles SMP](https://smp.readthedocs.io/en/latest/models.html) · [Transformations conjointes](https://albumentations.ai/docs/3-basic-usage/semantic-segmentation/)

<a id="train-and-use-an-instance-counter"></a>

## Entraîner et utiliser un modèle de comptage

L’opérateur du site fournit un modèle local de confiance `count.pt` pour la détection ou la segmentation d’instances. Consignez les classes, le seuil de confiance, les paramètres de découpage en tuiles et le protocole d’évaluation. Vous pouvez entraîner un premier détecteur local avec Ultralytics.

```sh
uv run --locked yolo detect train model=yolo11n.yaml data=/site/annotations/data.yaml pretrained=False
```

Pour produire un masque par instance, utilisez `yolo segment train model=yolo11n-seg.yaml` avec des annotations polygonales. Montez le point de contrôle retenu dans l’hôpital concerné. Dans le portail, choisissez **Entraîner le modèle de comptage** et indiquez le nom du jeu de données local annoté pour poursuivre l’entraînement. Les modèles de segmentation et de comptage entraînés peuvent être partagés dans une [étude entre établissements](federation.md).

Pour l’inférence, choisissez **Comptage d’instances** et déposez les images. Le processus de calcul découpe les grandes images en tuiles, replace ses prédictions dans les coordonnées d’origine et élimine les doublons des zones de chevauchement. Le résultat JSON contient l’empreinte du point de contrôle, les seuils, les totaux par image et par plan, ainsi que la classe, le score de confiance et les coordonnées de chaque détection. Utilisez des annotations indépendantes pour examiner les faux positifs et les objets manqués. [Benchmark de comptage](benchmark.md)

<a id="follow-a-job"></a>

## Suivre une tâche

Dans la file des traitements et la liste des participants d’une étude, un message signale une interruption de la connexion. Les dernières données reçues restent consultables. Un second message indique que la prochaine actualisation a réussi. Le lien du résultat garde le focus clavier tant que ce résultat est présent.

Si la lecture du suivi ne se termine pas dans les 30 secondes, le navigateur l’interrompt, garde les dernières données reçues et réessaie au cycle suivant. La pause manuelle suspend ces tentatives.

Pour figer l’affichage, choisissez **Mettre l’actualisation en pause**. Les traitements continuent sur le serveur. **Reprendre l’actualisation** demande aussitôt la situation courante. Sans JavaScript, rechargez la page pour consulter les nouvelles données.

Ouvrez **Historique des traitements** pour retrouver un traitement au-delà des 50 plus récents. Filtrez par type et par état, ou saisissez son UUID complet. Chaque ligne indique la date du dépôt. Un traitement terminé donne accès à son résultat. Si une revue est enregistrée pour un traitement terminé ou en quarantaine, choisissez **Lire le compte rendu de validation** pour accéder à sa décision et aux motifs consignés dans le portail. **Fiche de validation (JSON-LD)** ouvre les données structurées du même traitement. Les libellés distinguent les deux destinations dans le contexte de la ligne du traitement. [WCAG 2.2, fonction du lien selon le contexte](https://www.w3.org/WAI/WCAG22/Understanding/link-purpose-in-context.html)

Sur le sous-domaine qui a servi au dépôt, le propriétaire peut suivre la tâche et télécharger le résultat final. Le processus de calcul renouvelle son bail pendant l’exécution. Si le bail expire, un processus peut reprendre la tâche avec une nouvelle tentative et une nouvelle clé de sortie. Dans une étude entre établissements, chaque propriétaire peut également suivre l’avancement des sites participants.

Si le processus de calcul les transmet, la vue de progression affiche la durée écoulée, l’utilisation du processeur, le pic de mémoire vive, le stockage temporaire et les transferts réseau mesurés. Dans le tableau de bord, **Activité de l’espace** ouvre l’historique paginé réservé au propriétaire. Il comprend les connexions réussies, les déconnexions et les refus d’accès pour les utilisateurs identifiés. [Définition des mesures et portée du journal](observabilite.md#worker-resources-and-network-traffic)

<a id="search-the-scientific-catalogue"></a>

## Recherche dans le catalogue scientifique

Dans le conseiller scientifique, chaque membre peut choisir un avatar médical pour son propre espace de travail, écouter la réponse ou continuer dans le texte. [Choisissez un guide et utilisez la lecture vocale](scientific-avatars.md)

Sélectionnez la tâche, le format d'image et l'architecture optionnelle. Un catalogue hybride PostgreSQL et Qdrant relie les entrées installées timm/SMP avec des cartes modèles officielles, de la documentation et des publications archivées. Les liens identifient les papiers d'architecture, les cartes de poids, les familles de modèles, les bibliographies de modules et les méthodes connexes. CSATv2 a une référence contextuelle aux méthodes de fréquence. L'original vérifié MA-Net est publié par IEEE. [CSATv2](https://huggingface.co/docs/timm/main/models/csatv2) · [MA-Net](https://ieeexplore.ieee.org/document/9201310)

Pour une première recherche, choisissez **Segmentation**, laissez l'architecture vide et entrez `polyp segmentation` dans **Mots-clés de recherche publique**. Ouvrir une carte d'étude et suivre un passage à sa page PDF citée. Les sections arXiv et PubMed montrent les découvertes actuelles. Une citation de catalogue correspondante désigne le fournisseur qui l'a également trouvée. Lorsque configuré, un serveur privé Ollama peut classer les candidats en utilisant la citation IDs vérifiée par le service. Évaluer les modèles présélectionnés sur des patients séparés et, si possible, sur des données d'un autre hôpital [Statut de recherche et importation d'Athéna](knowledge.md#verify-a-running-search) · [Corpus et traçage](observabilite.md) · [Métriques rechargés](https://doi.org/10.1038/s41592-023-02151-z)

Pour actualiser les références publiques, exécutez ces commandes depuis `imaging/`.

```sh
uv run --locked python tools/refresh_cards.py
uv run --locked --extra rag python tools/refresh_literature.py
uv run --locked --extra rag python -m workshop_ml.catalog
```

[Annoter un exemple et segmenter une zone](image-annotation.md).
