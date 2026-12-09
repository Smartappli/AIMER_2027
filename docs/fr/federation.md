<a id="train-across-hospitals"></a>

# Train à travers les hôpitaux

[English](../federation.md) · **Français** · [Nederlands](../nl/federation.md) · [Deutsch](../de/federation.md)

L'atelier offre une formation indépendante, une formation successive et Flower moyenne fédérée. Chaque propriétaire autorise la formation locale. L'ouvrier du site lit les annotations de son propre répertoire monté.

Le [guide de l'architecture](architecture.md#cross-institution-training-and-release) cartographie les rôles du portail, des travailleurs du site et des trois évaluateurs indépendants du modèle.

<a id="start-a-cross-hospital-study"></a>

## Commencez une étude interhospitalière

1. Former un modèle de segmentation ou de comptage dans l'atelier d'imagerie. Un parcours de segmentation fédéré peut également être le modèle de départ. Un rapport de comptage contient des détections et ne peut servir de point de contrôle.
2. Dans **Études entre établissements → Partager un modèle entraîné**, ouvrez le formulaire de partage d’un modèle entraîné. Choisissez le modèle de départ, le mode d’entraînement et le profil anti-empoisonnement. Indiquez, dans l’ordre, les domaines des hôpitaux, centres de recherche, universités ou équipes participants. Le portail conserve une copie privée des poids sélectionnés, en lecture seule.
3. Chaque participant s'inscrit sur le sous-domaine invité et ouvre l'étude. Son propriétaire entre le nom d'un ensemble de données locales préparé et le nombre d'époques. La page d'étude montre les progrès de chaque site. Une étape ratée peut être rejugée par le propriétaire de ce site.

Dépliez la comparaison pour voir les résultats sur les mêmes 20 panels synthétiques. V2 a détecté 719 incidents sur 960 et déclenché 118 fausses alertes sur 960 tours sains. V3 a détecté 700 incidents et déclenché 84 fausses alertes. Le choix vaut pour tous les participants et toutes les rondes. L’organisateur peut le modifier jusqu’à la création du premier traitement d’entraînement. Les études existantes conservent leur politique, sauf si l’organisateur choisit un profil avant le démarrage. Chaque hôpital doit approuver les règles choisies avant la validation du modèle de départ. [Inscrire les profils](model-validation.md#study-poisoning-profiles) · [Benchmark](benchmark.md#three-hospital-poisoning-detection)

| Mode | Poids de départ au site B | Poids de départ au site C | Qui peut télécharger le résultat |
| --- | --- | --- | --- |
| Versions individuelles | Point de contrôle d'origine | Le même point de contrôle original | Chaque propriétaire télécharge sa propre version et peut la partager explicitement dans une nouvelle étude. |
| Modèle partagé successif | Point de contrôle d'origine | Version terminée | L'initiateur et les sites invités peuvent télécharger le dernier point de contrôle partagé après la dernière étape. |
| Flower moyenne fédérée | La graine en ronde un, puis l'agrégat précédent | Les poids initiaux du même tour | L'auteur et les participants téléchargent le modèle commun après les rondes demandées. |

Pour une démonstration locale, le portail peut faire la moyenne de fichiers de poids. Le service organisateur peut alors lire les contributions individuelles. Pour une moyenne confidentielle entre établissements, choisissez **Entraînement fédéré** et inscrivez trois évaluateurs indépendants. [Agrégation chiffrée](secure-aggregation.md)

L'organisateur peut éditer le modèle, le mode, les participants et la commande avant le début de la formation. Les invités peuvent refuser une invitation en attente. L'annulation d'une étude révoque les emplois en attente et en cours d'emploi et empêche de nouvelles formations. La page d'étude rafraîchit les progrès pour chaque site. Le personnel autorisé peut effectuer des recherches, inspecter les participants et annuler certaines études dans l'administration centrale de Django.

Un travailleur hospitalier peut traiter les téléchargements soumis par ses départements. Une équipe qui s'entraîne sur un ensemble de données monté a besoin de son propre travailleur, jeton et monture. Seuls les tenseurs modèles sont échangés dans ces études. L'entrée signée URL permet au travailleur affecté d'accéder au poste de contrôle sélectionné. Les images, annotations, manifestes de cas et téléchargements privés d'emplois restent limités.

<a id="prepare-a-dataset-at-each-participating-site"></a>

## Préparer un ensemble de données sur chaque site participant

<a id="reserve-a-training-device"></a>

### Réserver un appareil d'entraînement

Le propriétaire choisit **Automatic**, **CPU**, **GPU** ou **NPU** dans l'atelier d'imagerie ou lors de l'inscription d'un site. Chaque hôpital peut faire son propre choix pour la même étude. Plus tard Flower rounds conservent le choix du site. Ouvrir **Computer la capacité** dans l'atelier d'imagerie pour voir la file d'attente locale, les emplois en cours et les appareils signalés par les travailleurs autorisés. Un ministère peut également voir la capacité partagée de son établissement mère pour les téléchargements.

La sélection automatique préfère un accélérateur d'entraînement gratuit avec la mémoire libre la plus rapportée. Un noeud CPU-only donne une formation automatique à un nœud ralenti accéléré sur le même site. Un hôte dont les accélérateurs sont occupés garde l'entraînement automatique en attente. Explicite GPU ou NPU demande à attendre que cette classe de dispositif d'entraînement soit disponible. Le planificateur prend le plus ancien emploi admissible. Une demande non satisfaite laisse des emplois compatibles derrière elle éligible. Les rapports de comptage et l'agrégation des points de contrôle ont un emplacement distinct CPU.

Le travailleur découvre CUDA et ROCm GPUs, Intel XPU GPUs, Apple Metal GPUs et Ascend NPUs à travers leurs runtimes PyTorch. Intel OpenVINO NPUs sont listés pour inférence. Sur Windows et Linux, un périphérique visible uniquement par son pilote a un statut distinct dans l'inventaire. Le travailleur commence un processus isolé par créneau de formation, jusqu'au processus CPU Nombre et `WORKER_MAX_JOBS` (par défaut 8). `WORKER_MIN_FREE_MIB` par défaut à 512 et s'applique là où le moteur signale la mémoire libre. Les dimensions réelles du modèle, du lot et de l'entrée déterminent la mémoire requise. [PyTorch CUDA](https://docs.pytorch.org/docs/stable/cuda.html) · [Intel XPU](https://docs.pytorch.org/docs/stable/notes/xpu.html) · [Pomme métal](https://docs.pytorch.org/docs/stable/notes/mps.html) · [Ascend PyTorch](https://github.com/Ascend/pytorch) · [OpenVINO NPU](https://docs.openvino.ai/2026/openvino-workflow/running-inference/inference-devices-and-modes/npu-device.html)

Les environnements Linux et Windows par défaut utilisent les roues verrouillées CPU . Pour activer l'accélération pour un travailleur Docker, installer le pilote hôte correspondant, exposer uniquement les appareils de cet hôpital, et construire le travailleur avec sa distribution PyTorch. Par exemple, ensemble `ALPHA_TORCH_ACCELERATOR=cu134` pour NVIDIA CUDA ou `xpu` pour Intel et reconstruction `alpha-worker`. L'image installe les variantes d'accélérateur des sorties PyTorch et torchvision du projet à partir de l'index officiel des roues. Sur les installations natives, appliquer la paire de roues correspondante dans l'environnement des travailleurs. Une installation Ascend nécessite également une extension d'exécution CANN compatible et PyTorch [Indice des roues PyTorch](https://download.pytorch.org/whl/).

Un exemple Compose redéfinition pour un NVIDIA host assigne GPU 0 à Alpha.

```yaml
services:
  alpha-worker:
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              device_ids: ["0"]
              capabilities: [gpu]
```

Pour Intel sur Linux, passez le nœud de rendu du site via Compose `devices`, par exemple `/dev/dri/renderD128:/dev/dri/renderD128`, avec la permission de l'ouvrir. Utilisez un seul `WORKER_NODE_ID` pour chaque noeud physique dans le bassin d'un site. Les processus de partage d'un espace de noms d'appareil utilisent le même nœud ID. Assigner des dispositifs physiques disjoints pour séparer les hôpitaux et maintenir l'ordre de l'appareil visible stable à travers les répliques. Après avoir démarré un travailleur, vérifiez l'état de formation du dispositif en **Capacité de calcul**. [Compose les réservations GPU](https://docs.docker.com/compose/how-tos/gpu-support/) · [Mesure des ressources](observabilite.md#worker-resources-and-network-traffic)

Pour vérifier une installation accélérée à l'aide d'une image synthétique, set `AIMER_TEST_TRAIN_DEVICE` sur un identifiant montré par le travailleur, tel que `xpu:0`. Depuis `imaging/`, courir `python -m unittest discover -s tests -p test_worker.py` dans cet environnement. Le test de segmentation forme un modèle timm/SMP et ouvre son poste de contrôle sauvegardé.

Sur l'hôte de vérification Windows, PyTorch 2.15.0+xpu a formé un SMP U-Net avec un timm encodeur ResNet-18 pour une époque sur deux images synthétiques 128 × 128. L'Intel Arc 140T a signalé une allocation maximale de 277.84 MiB. OpenVINO 2026.5 a également découvert le boost Intel AI NPU et a effectué un contrôle d'inférence synthétique séparé. L'atelier présente cela NPU comme étant une inférence seulement.

<a id="mount-the-local-training-data"></a>

### Monter les données de formation locales

Monter une racine et un ensemble de données privés `SITE_DATASETS_DIR` sur ce travailleur. Utilisations de composants `/site/datasets`. Un propriétaire qui entre `histology` sélectionne `/site/datasets/histology/`. Chaque hôpital peut utiliser un nom local différent.

Pour la segmentation timm/SMP, mettez ceci `manifest.json` dans le répertoire sélectionné. Utilisez les chemins relatifs à ce répertoire.

```json
{"cases": [{"image": "images/field-01.png", "mask": "masks/field-01.png"}]}
```

Pour la détection Ultralytics ou la segmentation par instance, fournir `data.yaml`, un répertoire d'images et les étiquettes de texte correspondantes YOLO. Utilisez des boîtes de délimitation pour la détection et les polygones par exemple la segmentation. L'ordre de division et de classe d'entraînement doit correspondre à l'architecture de détecteur de confiance du site `COUNT_WEIGHTS`. Échange de points de contrôle safetensors Construire le modèle à partir du modèle de confiance local.

```yaml
train: images/train
names: [cell, marker]
```

Placez les images dans `images/train/` et leurs étiquettes dans `labels/train/`. Dans l'atelier, **Le modèle de comptage des formations** produit un point de contrôle partageable à partir de cet ensemble de données. `COUNT_TRAIN_SIZE` définit la résolution d'entraînement locale et les pixels par défaut à 640.

<a id="standalone-flower-grpc-deployment"></a>

## Déploiement autonome Flower gRPC

Chaque hôpital entraîne un U-Net de SMP avec un encodeur ResNet-18 de timm sur ses propres images. Dans une étude chiffrée, les évaluateurs autorisés examinent les trois modèles proposés. Le coordinateur reçoit les contributions chiffrées et les informations nécessaires pour en calculer la moyenne. Les trois hôpitaux doivent approuver le résultat. Chaque hôpital enregistre alors le même modèle.

Préparer un privé `manifest.json` en `FEDERATION_DATA_DIR` sur chaque site. Composez des montures `sites/alpha/federation/`, `sites/beta/federation/` et `sites/gamma/federation/` sur leurs travailleurs respectifs. Inclure l'identificateur de l'étude partagée.

```json
{
  "study": "segmentation-pilot",
  "cases": [{"image": "images/slice-001.png", "mask": "masks/slice-001.png"}]
}
```

Commencez la coordination de cette étude.

```sh
docker compose --profile federation up -d flower
```

Chaque propriétaire ouvre **Entraînement fédéré**, choisit `resnet18 / unet`, indique le nombre d’époques locales et laisse vide le champ de dépôt d’images. Il faut exactement trois hôpitaux. Réglez `FLOWER_ROUNDS` sur le nombre de tours inscrit dans le registre de l’étude. Chaque nouveau tour part du modèle commun approuvé.

Un déploiement hospitalier exige TLS et un registre de confiance. Pour une démonstration isolée sur données synthétiques, l’opérateur peut explicitement activer les contributions en clair avec `FLOWER_DEMO_INSECURE=1`. Réglez `FLOWER_CA` sur les workers et `FLOWER_CA`, `FLOWER_CERT`, `FLOWER_KEY` sur le coordinateur. `FLOWER_ADDRESS` est la destination des workers et `FLOWER_LISTEN` l’adresse d’écoute du coordinateur. [Agrégation chiffrée et garde des clés par trois hôpitaux](secure-aggregation.md).

Le test de transport fait appel à un véritable coordonnateur du GRPC et trois processus hospitaliers sur le retour en boucle. Il vérifie que Alpha, Beta et Gamma terminent chaque entraînement local et reçoivent des poids agrégés identiques. De `imaging/`, run `uv run --locked python -m unittest discover -s tests -p test_federation_transport.py`.
