# Étude fédérée entre établissements

Un hôpital conserve ses images, ses masques et ses statistiques de normalisation sur son serveur. Le coordinateur partage les poids entraînables. Chaque site ajuste le même U-Net SMP à encodeur timm ResNet18 et renvoie ses paramètres et son nombre de champs. Flower calcule une moyenne pondérée par ce nombre. Le coordinateur réexpédie l’agrégat pour évaluation locale. Chaque participant sauvegarde les paramètres communs avec ses propres statistiques de normalisation. La perte renvoyée décrit le jeu d’apprentissage local et sert de diagnostic de calcul.

## Préparer chaque participant

Un opérateur prépare le répertoire privé de l’hôpital. Pour le Compose local, utilisez `sites/alpha/federation/` et `sites/beta/federation/`, ou les montages `ALPHA_SITE_DATA` et `BETA_SITE_DATA`. Chaque répertoire contient son propre `manifest.json`, par exemple :

```json
{
  "study": "segmentation-pilot",
  "cases": [
    {"image": "images/coupe-001.png", "mask": "masques/coupe-001.png"}
  ]
}
```

Les chemins sont relatifs au dossier du manifeste. Utilisez un identifiant unique pour chaque étude, partagé avec le portail et les participants. Dans **Atelier d’imagerie**, chaque propriétaire lance **Entraînement fédéré** avec le couple `resnet18 / unet`, le nombre d’époques locales voulu et des champs de fichiers vides. Les propriétaires peuvent suivre les étapes locales et récupérer la dernière agrégation reçue. Le nombre de participants par défaut est deux.

## Transport Flower gRPC

Le Compose local propose un réseau de démonstration privé. Lancez le coordinateur pour une étude avec :

```sh
docker compose --profile federation up -d flower
```

Après la fin d’une étude, relancez un processus de coordination pour la suivante. Pour une installation interétablissements, configurez le réseau privé et l’authentification des sites au frontal. Configurez `FLOWER_CA` pour les clients, et `FLOWER_CA`, `FLOWER_CERT`, `FLOWER_KEY` pour le coordinateur, avec `FLOWER_DEMO_INSECURE` désactivé. `FLOWER_ADDRESS` désigne le coordinateur, `FLOWER_LISTEN` son interface, `FLOWER_SITES` le nombre minimal de participants et `FLOWER_ROUNDS` le nombre de rondes. [Flower](https://flower.ai/docs/framework/)

## Transport chiffré par fichiers avec syft-flwr

Installez le service avec `uv sync --project imaging --locked --extra syft --python 3.12`. Le verrou conserve le protocole Flower attendu par SyftBox et applique les correctifs de `cryptography` et de `wcmatch` au-delà des bornes déclarées par Flower et syft-core. Le profil de déploiement exclut le simulateur Ray et les exemples Flower Datasets. Le test d’intégration exerce le transport chiffré sur deux sites avec leurs images locales.

L’extra `syft` du service imagerie verrouille `syft-flwr 0.5.3` et `flwr 1.25.0`, la version demandée par sa distribution. Les identités SyftBox des deux responsables des données et celle du coordinateur doivent être distinctes. Installez et connectez un client SyftBox par identité au réseau retenu par les établissements. Ce client assure la synchronisation du répertoire local. Les services AIMER consomment les configurations existantes. [Projet syft-flwr](https://github.com/OpenMined/syft-flwr) · [SyftBox](https://github.com/OpenMined/syftbox)

- Renseignez `SYFT_AGGREGATOR` et `SYFT_DATASITES` (adresses des participants séparées par une virgule).
- Définissez `SYFT_ALPHA_DIR`, `SYFT_BETA_DIR` et `SYFT_CENTRAL_DIR` vers trois répertoires propres à leurs identités. Dans chaque montage `/syft`, placez `config.json` et le répertoire SyftBox synchronisé. Le `data_dir` enregistré dans cette configuration doit se résoudre **dans le conteneur**, par exemple `/syft/workspace`.
- Attribuez à chaque opérateur uniquement les clés de sa propre identité. Les données d’étude se trouvent dans `FEDERATION_DATA_DIR`, en dehors du répertoire synchronisé. Vérifiez la disponibilité des clés publiques et les autorisations du projet sur les datasites.
- Utilisez le même `FLOWER_STUDY` partout. `SYFT_TIMEOUT` règle l’attente maximale d’une réponse en secondes. Dimensionnez-la pour les poids et la liaison de l’hôpital.

```sh
docker compose -f compose.yaml -f compose.syft.yaml --profile federation up -d --build
```

Le worker valide l’identité et le nom de l’étude. Il transmet ses paramètres avec Flower ClientApp sur le transport chiffré de syft-flwr. Le serveur utilise SyftGrid, attend chaque réponse, agrège puis renvoie les poids à chaque site. La ronde échoue si un participant manque. Le test d’intégration lance trois processus, crée deux jeux d’images synthétiques distincts et vérifie que les deux hôpitaux obtiennent la même empreinte des paramètres finaux. Les données brutes restent hors du répertoire d’échange.

Le chiffrement protège les échanges. Le coordinateur a accès aux mises à jour individuelles pour la moyenne pondérée. Une étude nécessitant de la confidentialité différentielle ou de l’agrégation sécurisée exige un protocole additionnel.
