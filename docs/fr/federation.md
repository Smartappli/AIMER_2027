<a id="train-across-hospitals"></a>

# Entraîner un modèle entre hôpitaux

[English](../federation.md) · **Français** · [Nederlands](../nl/federation.md) · [Deutsch](../de/federation.md)

Les hôpitaux peuvent adapter séparément un même modèle, transmettre un point de contrôle d’un site au suivant ou moyenner leurs mises à jour avec Flower. Chaque propriétaire autorise l’entraînement sur son site. Le nœud de calcul lit les annotations depuis un volume monté localement.

Le portail organise l’étude, les nœuds de calcul entraînent le modèle sur leur site et trois évaluateurs indépendants examinent les modèles proposés. [Rôles et échanges dans l’architecture](architecture.md#cross-institution-training-and-release)

<a id="start-a-cross-hospital-study"></a>

## Démarrer une étude entre établissements

1. Entraînez un modèle de segmentation ou de comptage dans l’atelier d’imagerie. Un modèle de segmentation issu d’un entraînement fédéré achevé peut aussi servir de point de départ. Le rapport de comptage contient les détections et ne fournit pas de point de contrôle.
2. Dans **Études entre établissements → Partager un modèle entraîné**, ouvrez le formulaire de partage d’un modèle entraîné. Choisissez le modèle de départ, le mode d’entraînement et le profil anti-empoisonnement. Indiquez, dans l’ordre, les domaines des hôpitaux, centres de recherche, universités ou équipes participants. Le portail conserve une copie privée des poids sélectionnés, en lecture seule.
3. Dans chaque site invité, le propriétaire se connecte sur son sous-domaine, ouvre l’étude et renseigne le nom du jeu de données local préparé ainsi que le nombre d’époques. La page de l’étude affiche la progression de chaque site. En cas d’échec, le propriétaire du site concerné peut relancer son étape.

Dépliez la comparaison pour voir les résultats sur les mêmes 20 panels synthétiques. V2 a détecté 719 incidents sur 960 et déclenché 118 fausses alertes sur 960 tours sains. V3 a détecté 700 incidents et déclenché 84 fausses alertes. Le choix vaut pour tous les participants et toutes les rondes. L’organisateur peut le modifier jusqu’à la création du premier traitement d’entraînement. Les études existantes conservent leur politique, sauf si l’organisateur choisit un profil avant le démarrage. Chaque hôpital doit approuver les règles choisies avant la validation du modèle de départ. [Inscrire les profils](model-validation.md#study-poisoning-profiles) · [Benchmark](benchmark.md#three-hospital-poisoning-detection)

| Mode | Poids de départ au site B | Poids de départ au site C | Qui peut télécharger le résultat |
| --- | --- | --- | --- |
| Versions individuelles | Point de contrôle initial d’A | Même point de contrôle initial | Chaque propriétaire télécharge sa propre version et peut la partager explicitement dans une nouvelle étude. |
| Modèle partagé successivement | Point de contrôle initial d’A | Version achevée par B | À la fin de la dernière étape, l’organisateur et les sites invités peuvent télécharger le modèle final. |
| Moyenne fédérée avec Flower | Modèle initial au premier tour, puis agrégat précédent | Mêmes poids de départ pour le tour concerné | L’organisateur et les participants peuvent télécharger le modèle commun après le nombre de tours prévu. |

Ouvrez l’**Historique des contributions** pour retrouver chaque traitement d’entraînement ou d’agrégation enregistré, l’établissement responsable et son statut actuel. Dans une étude successive, les étapes suivent l’ordre des invitations. Dans une étude Flower, chaque ronde affiche les entraînements locaux puis l’agrégation dès que ce traitement est créé. Cette distinction reprend les mises à jour locales et le calcul itératif de leur moyenne décrits par McMahan et ses collègues. Une relance actualise la même ligne. Le propriétaire du traitement peut ouvrir sa fiche de validation lorsqu’un rapport est disponible pour le modèle terminé ou placé en quarantaine. [McMahan et al., AISTATS 2017](https://proceedings.mlr.press/v54/mcmahan17a.html)

Pour une démonstration locale, le portail peut faire la moyenne de fichiers de poids. Le service organisateur peut alors lire les contributions individuelles. Pour une moyenne confidentielle entre établissements, choisissez **Entraînement fédéré** et inscrivez trois évaluateurs indépendants. [Agrégation chiffrée](secure-aggregation.md)

Avant l’entraînement, l’organisateur peut modifier le modèle, le mode, la liste des participants et leur ordre. Les invités peuvent décliner une invitation en attente. L’annulation d’une étude révoque les tâches en attente ou en cours et empêche un nouvel entraînement. La page de l’étude actualise la progression de chaque site. Le personnel habilité peut retrouver les études, consulter leurs participants et annuler les études sélectionnées dans l’administration centrale Django.

Le nœud d’un hôpital peut traiter les fichiers déposés par ses services. Une équipe qui entraîne un modèle sur un jeu de données monté localement a besoin de son propre nœud, de son jeton et de son volume. Les sites échangent uniquement les tenseurs des modèles. L’URL d’entrée signée autorise le nœud désigné à lire le point de contrôle sélectionné. Les images, annotations, manifestes de cas et téléchargements privés restent réservés aux personnes autorisées dans l’hôpital d’origine.

<a id="prepare-a-dataset-at-each-participating-site"></a>

## Préparer un ensemble de données sur chaque site participant

<a id="reserve-a-training-device"></a>

### Réserver une ressource de calcul pour l’entraînement

Dans l’atelier d’imagerie ou lors de l’inscription du site, le propriétaire choisit le mode **Automatique**, **CPU**, **GPU** ou **NPU**. Dans une même étude, chaque hôpital peut faire un choix différent, que Flower conserve d’un tour à l’autre. Ouvrez **Capacité de calcul** pour consulter la file d’attente locale, les tâches en cours et les périphériques signalés par les nœuds autorisés. Un service hospitalier voit également la capacité de son établissement mise à disposition pour les fichiers qu’il dépose.

Le mode automatique privilégie l’accélérateur d’entraînement disponible qui signale le plus de mémoire libre. Un nœud équipé uniquement de CPU cède la tâche à un nœud accéléré libre du même site. Si tous les accélérateurs sont occupés, la tâche automatique reste en attente. Une demande explicite de GPU ou de NPU attend un périphérique compatible. Le planificateur choisit la tâche admissible la plus ancienne et peut servir les tâches compatibles derrière une demande en attente. Les rapports de comptage et l’agrégation des poids ont un créneau CPU distinct.

PyTorch permet au nœud de détecter les GPU CUDA, ROCm, Intel XPU et Apple Metal, ainsi que les NPU Ascend. Les NPU Intel OpenVINO sont indiqués pour l’inférence. Sous Windows et Linux, le matériel détecté uniquement par le pilote possède un statut distinct. Le nœud démarre un processus isolé par créneau d’entraînement, dans la limite du nombre de processeurs accessibles au processus et de `WORKER_MAX_JOBS` (8 par défaut). Le minimum de mémoire libre `WORKER_MIN_FREE_MIB` vaut 512 par défaut et s’applique si le moteur communique cette mesure. Les besoins dépendent du modèle, de la taille des lots et des dimensions des entrées. [PyTorch CUDA](https://docs.pytorch.org/docs/stable/cuda.html) · [Intel XPU](https://docs.pytorch.org/docs/stable/notes/xpu.html) · [Apple Metal](https://docs.pytorch.org/docs/stable/notes/mps.html) · [Ascend PyTorch](https://github.com/Ascend/pytorch) · [NPU OpenVINO](https://docs.openvino.ai/2026/openvino-workflow/running-inference/inference-devices-and-modes/npu-device.html)

Sous Linux et Windows, l’environnement par défaut installe les paquets CPU aux versions verrouillées. Pour activer un accélérateur sur un nœud Docker, installez le pilote approprié sur l’hôte, exposez uniquement le matériel de cet hôpital et construisez l’image du nœud avec la distribution PyTorch correspondante. Pour Alpha, définissez par exemple `ALPHA_TORCH_ACCELERATOR=cu134` pour NVIDIA CUDA ou `xpu` pour Intel, puis reconstruisez `alpha-worker`. L’image utilise l’index officiel des paquets et conserve les versions de PyTorch et torchvision du projet. Sur une installation native, installez la paire de paquets correspondante dans l’environnement du nœud. Ascend exige aussi un environnement CANN et une extension PyTorch compatibles. [Paquets PyTorch](https://download.pytorch.org/whl/)

Dans cet exemple de surcharge Compose pour un hôte NVIDIA, le GPU 0 est réservé au site Alpha.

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

Sous Linux avec Intel, exposez le périphérique de rendu via `devices` dans Compose, par exemple `/dev/dri/renderD128:/dev/dri/renderD128`, avec le droit de l’ouvrir. Attribuez un `WORKER_NODE_ID` distinct à chaque nœud physique du site. Les processus qui partagent les mêmes périphériques utilisent le même identifiant de nœud. Réservez des périphériques physiques distincts aux différents hôpitaux et conservez le même ordre de visibilité sur les répliques. Après le démarrage, vérifiez l’état du périphérique pour l’entraînement dans **Capacité de calcul**. [Réservation des GPU dans Compose](https://docs.docker.com/compose/how-tos/gpu-support/) · [Mesures de ressources](observabilite.md#worker-resources-and-network-traffic)

Pour vérifier une installation accélérée sur une image synthétique, affectez à `AIMER_TEST_TRAIN_DEVICE` un identifiant affiché par le nœud, par exemple `xpu:0`. Dans cet environnement, exécutez `python -m unittest discover -s tests -p test_worker.py` depuis `imaging/`. Le test de segmentation entraîne un modèle timm/SMP puis ouvre le point de contrôle enregistré.

Sur le poste Windows de vérification, PyTorch 2.15.0+xpu a entraîné un U-Net SMP avec encodeur timm ResNet-18 pendant une époque sur deux images synthétiques de 128 × 128 pixels. Le GPU Intel Arc 140T a signalé un pic d’allocation de 277,84 Mio. OpenVINO 2026.5 a également détecté le NPU Intel AI Boost et exécuté un essai d’inférence synthétique séparé. Ce NPU figure dans l’atelier comme périphérique d’inférence uniquement.

<a id="mount-the-local-training-data"></a>

### Monter les données locales d’entraînement

Montez le répertoire privé des jeux de données sur le nœud de calcul et configurez `SITE_DATASETS_DIR`. Avec Compose, le chemin est `/site/datasets`. Si le propriétaire entre `histology`, il sélectionne `/site/datasets/histology/`. Chaque hôpital peut choisir son propre nom local.

Pour la segmentation timm/SMP, placez ce fichier `manifest.json` dans le dossier sélectionné. Les chemins sont relatifs à ce dossier.

```json
{"cases": [{"image": "images/field-01.png", "mask": "masks/field-01.png"}]}
```

Pour la détection ou la segmentation d’instances avec Ultralytics, fournissez `data.yaml`, le répertoire des images et les annotations texte YOLO correspondantes. Utilisez des rectangles pour la détection et des polygones pour la segmentation d’instances. La partition d’entraînement et l’ordre des classes doivent correspondre à l’architecture du détecteur local de confiance indiqué dans `COUNT_WEIGHTS`. Les sites échangent des points de contrôle au format safetensors. Construisez le modèle à partir du gabarit local approuvé.

```yaml
train: images/train
names: [cell, marker]
```

Placez les images dans `images/train/` et les annotations dans `labels/train/`. Dans l’atelier, **Entraîner le modèle de comptage** produit un point de contrôle partageable. `COUNT_TRAIN_SIZE` définit la résolution locale d’entraînement, fixée par défaut à 640 pixels.

<a id="standalone-flower-grpc-deployment"></a>

## Déploiement autonome Flower gRPC

Chaque hôpital entraîne un U-Net de SMP avec un encodeur ResNet-18 de timm sur ses propres images. Dans une étude chiffrée, les évaluateurs autorisés examinent les trois modèles proposés. Le coordinateur reçoit les contributions chiffrées et les informations nécessaires pour en calculer la moyenne. Les trois hôpitaux doivent approuver le résultat. Chaque hôpital enregistre alors le même modèle.

Dans chaque site, préparez un `manifest.json` privé dans `FEDERATION_DATA_DIR`. Compose monte les dossiers `sites/alpha/federation/`, `sites/beta/federation/` et `sites/gamma/federation/` sur leurs nœuds respectifs. Indiquez dans chaque manifeste le même identifiant d’étude.

```json
{
  "study": "segmentation-pilot",
  "cases": [{"image": "images/slice-001.png", "mask": "masks/slice-001.png"}]
}
```

Démarrez le coordinateur de l’étude.

```sh
docker compose --profile federation up -d flower
```

Chaque propriétaire ouvre **Entraînement fédéré**, choisit `resnet18 / unet`, indique le nombre d’époques locales et laisse vide le champ de dépôt d’images. Il faut exactement trois hôpitaux. Réglez `FLOWER_ROUNDS` sur le nombre de tours inscrit dans le registre de l’étude. Chaque nouveau tour part du modèle commun approuvé.

Un déploiement hospitalier exige TLS et un registre de confiance. Pour une démonstration isolée sur données synthétiques, l’opérateur peut explicitement activer les contributions en clair avec `FLOWER_DEMO_INSECURE=1`. Réglez `FLOWER_CA` sur les workers et `FLOWER_CA`, `FLOWER_CERT`, `FLOWER_KEY` sur le coordinateur. `FLOWER_ADDRESS` est la destination des workers et `FLOWER_LISTEN` l’adresse d’écoute du coordinateur. [Agrégation chiffrée et garde des clés par trois hôpitaux](secure-aggregation.md).

Le test de transport lance un véritable coordinateur gRPC et trois processus hospitaliers sur l’interface de bouclage. Il vérifie qu’Alpha, Beta et Gamma achèvent leur entraînement local et reçoivent les mêmes poids agrégés. Depuis `imaging/`, exécutez `uv run --locked python -m unittest discover -s tests -p test_federation_transport.py`.
