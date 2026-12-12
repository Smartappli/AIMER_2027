# Comment trois hôpitaux ouvrent un seul modèle commun

[English](../secure-aggregation.md) · **Français** · [Nederlands](../nl/secure-aggregation.md) · [Deutsch](../de/secure-aggregation.md)

Alpha, Beta et Gamma veulent entraîner un modèle commun tout en gardant leurs images sur place. Chaque hôpital part d’une copie du même modèle, dont les paramètres numériques sont appelés *poids*. Le coordinateur peut multiplier ces poids chiffrés par les effectifs publics et les additionner. Il faut l’accord des trois évaluateurs hospitaliers pour déchiffrer la somme. À effectifs égaux, si les hôpitaux proposent respectivement 2, 4 et 6 pour un poids, la valeur commune vaut 4.

```mermaid
sequenceDiagram
    participant H as Entraîneurs hospitaliers
    participant E as Trois évaluateurs indépendants
    participant C as Coordinateur
    H->>E: Modèle de chaque site par canal privé
    E->>E: Vérifier origine, influence et performance locale
    E->>C: Empreintes signées et contributions chiffrées
    E->>E: Les trois signent la même somme et l’ouvrent en privé
    E->>E: Comparer chaque poids et tester le nouveau modèle
    E->>C: Diffusion après trois signatures concordantes
```

## Choisir le mode de l’étude

Choisissez **Entraînement fédéré** pour la segmentation Flower avec l’encodeur timm ResNet-18 et le décodeur U-Net de SMP. Les études qui conservent une copie adaptée ou passent un modèle au site suivant partagent explicitement un modèle de départ approuvé. Dans l’ancien mode de moyenne piloté par le portail, le worker organisateur accède aux contributions individuelles. Sur un domaine institutionnel, le portail exige par défaut la moyenne chiffrée. Pour imposer cette règle en local, réglez `FEDERATION_REQUIRE_FHE=1` sur le portail.

**Qui voit quoi ?** Images d’entraînement et cas de validation restent dans leur établissement. Les évaluateurs indépendants autorisés peuvent examiner les trois modèles individuels en clair pour détecter un empoisonnement. Le coordinateur reçoit les contributions chiffrées, les effectifs, les empreintes signées, les mesures d’évaluation de la moyenne et le modèle commun approuvé. Quiconque connaît deux entrées et leur somme exacte peut déduire la troisième. Le protocole d’étude doit donc fixer les accès, la participation, la conservation et le risque de collusion.

## Mise en place par l’équipe informatique

Avant l'enrôlement, exécutez `python -m workshop_ml.secure_round plan` dans l'environnement d'imagerie. Le plan compte les paramètres fédérés de U-Net ResNet-18 à partir de leurs formes puis appelle le binaire installé. Il affiche sur la sortie standard le nombre de tenseurs, de coordonnées et de blocs ainsi que les octets par contribution chiffrée, par somme et par part d'ouverture. Une contribution et la somme ont la même taille. Pour une longueur connue, utilisez directement `aimer-fhe profile 16385`. Cette estimation hors ligne concerne les fichiers du protocole. Prévoyez séparément les copies temporaires, les clés et le transport.

Le [plan de dimensionnement et de vérification du circuit BGV](../plans/agregation-homomorphe.fr.md) décrit les quantités à comparer, le rôle des évaluateurs et les références scientifiques vérifiées.

1. Déployez l’image du service d’imagerie, qui contient `aimer-fhe`. Pour compiler sur un poste, utilisez Go 1.27.5 dans `imaging/secureagg` et les commandes ci-dessous. Si nécessaire, donnez à `AIMER_FHE_BIN` le chemin absolu de l’exécutable. Chaque hôpital crée une fois son identité de signature sur la machine de son évaluateur. Protégez le dossier privé et authentifiez les clés publiques et les empreintes des politiques par un canal indépendant.

```sh
go test -mod=readonly ./...
go build -mod=readonly -o /opt/aimer/bin/aimer-fhe .
```

2. Depuis l’environnement Python d’imagerie, générez l’identité locale. Sur le poste d’inscription, réunissez les trois clés **publiques** et les politiques approuvées. Créez un annuaire d’étude et distribuez la même copie de confiance en lecture seule aux sites, au coordinateur et au service de diffusion du portail. Remplacez les chemins de l’exemple par ceux de votre étude.

```sh
python -m workshop_ml.secure_round identity /private/authority
python -m workshop_ml.secure_round enroll /trusted/roster.json --study segmentation-pilot \
  --baseline /trusted/seed.safetensors --policy v1 --rounds 2 \
  --hospital alpha /trusted/alpha.pub /trusted/alpha-policy.json \
  --hospital beta /trusted/beta.pub /trusted/beta-policy.json \
  --hospital gamma /trusted/gamma.pub /trusted/gamma-policy.json
```

| Réglage | Destinataire et rôle |
| --- | --- |
| `FHE_ROSTER`, `FHE_PUBLIC_EXCHANGE` | Les quatre rôles. L’échange réservé aux participants contient les messages signés, les données chiffrées et les moyennes approuvées. |
| `FLOWER_BASELINE` | Coordinateur, entraîneurs et évaluateurs. Utiliser le même fichier safetensors initial vérifié. |
| `FHE_SITE_INBOX` | Réservé à l’entraîneur d’un seul site et à son évaluateur. Contient le candidat à examiner. |
| `FHE_REVIEW_EXCHANGE` | Réservé aux trois évaluateurs. Contient les candidats en clair, les parts de déchiffrement et la moyenne proposée. |
| `FHE_SITE_STATE`, `REVIEW_SITE`, `REVIEW_ROOT`, `QUALITY_AUDIT_DB` | Pour chaque évaluateur, sa clé privée et son registre de rondes, son nom inscrit, ses références de validation en lecture seule et son journal d’alertes persistant. `MLFLOW_TRACKING_URI` désigne la destination MLflow. |

3. Isolez ces dossiers par montages, identités d’accès, stockage chiffré et transport authentifié. Le système de fichiers de destination doit permettre la publication atomique par lien physique. Le coordinateur ne doit avoir accès ni à l’échange des évaluateurs, ni aux boîtes locales, ni aux dossiers de clés. Réglez `FLOWER_STUDY`, `FLOWER_ROUNDS`, le `HOSPITAL_HOST` des workers, TLS et le jeu local selon le guide de fédération. Démarrez un évaluateur par site, puis le coordinateur. Chaque propriétaire lance la même étude.

Sous Linux, affectez un groupe autorisé distinct à chaque échange. Activez le bit setgid et une ACL par défaut qui autorise ce groupe à accéder aux nouveaux dossiers. Ce groupe pourra lire les fichiers publiés. Réservez chaque dossier de signature à son évaluateur. Sous Windows, accordez les droits hérités aux comptes de service concernés sur chaque dossier partagé.

```sh
python -m workshop_ml.secure_round peer
```

## Déployer chaque rôle sur son propre hôte

Copiez la [configuration du nœud de calcul](../../deploy/hospital/secure-worker.yaml) dans le fichier privé `compose.local.yaml` du nœud installé. Indiquez le nom TLS et le port du coordinateur dans `FLOWER_ADDRESS`, dans le fichier `settings.env` du nœud, puis reprenez l’installation. Sur la machine indépendante de l’évaluateur, utilisez la [configuration de l’évaluateur](../../deploy/hospital/secure-evaluator.yaml). Sur le portail central, associez la [configuration du coordinateur](../../deploy/hospital/secure-coordinator.yaml) au fichier Compose du dépôt. Exécutez chaque commande depuis la racine du dépôt sur l’hôte concerné.

Indiquez les chemins absolus dans un fichier d’environnement privé pour chaque rôle. `FHE_ENROLLMENT_DIR` contient uniquement le registre approuvé `roster.json`, le modèle initial `seed.safetensors` et le certificat `flower-ca.pem`. Tous les participants accèdent à `FHE_PUBLIC_DIR`. Un hôpital et son évaluateur partagent `FHE_INBOX_DIR`. Seuls les trois évaluateurs partagent `FHE_REVIEW_DIR`. Chaque évaluateur renseigne aussi son dossier de clés `FHE_AUTHORITY_DIR`, ses cas de validation `FHE_VALIDATION_DIR`, son identifiant `REVIEW_SITE` et son service `MLFLOW_TRACKING_URI`. Le coordinateur renseigne l’adresse IP réservée à l’étude dans `FHE_BIND_ADDRESS` et son dossier privé `FHE_TLS_DIR` contenant `server.pem` et `server.key`. Réglez `FLOWER_STUDY` et `FLOWER_ROUNDS` conformément au registre. Préparez les montages partagés sur un stockage chiffré et authentifié avant le démarrage.

Dans le fichier d’environnement central, indiquez les trois sous-domaines inscrits dans `MODEL_REVIEW_SITES`, séparés par des virgules, par exemple `north-hospital,university-centre,research-clinic`. Dans `HOSPITAL_WORKER_TOKENS`, associez chaque nom de schéma PostgreSQL (tel que `north_hospital`) à son jeton de calcul, sous forme d’objet JSON privé. Pour les évaluations ordinaires, `REVIEW_ENDPOINTS` associe à chaque sous-domaine inscrit un objet contenant les champs `url` et `token` de son évaluateur. Sur un domaine externe, renseignez dans `INTERNAL_PORTAL_URL` l’adresse HTTPS du portail accessible au service de vérification. La démonstration locale utilise Alpha, Beta et Gamma par défaut.

```sh
docker compose --project-directory . --env-file /private/evaluator.env -f deploy/hospital/secure-evaluator.yaml run --build --rm evaluator
docker compose --env-file /private/central.env -f compose.yaml -f deploy/hospital/secure-coordinator.yaml --profile federation up -d --build portal model-release flower
```

L’évaluateur démarre le service `evaluator-alerts` sur sa propre machine. Tous deux partagent le volume local `evaluator-audit`. Lorsque MLflow est indisponible, le service reprend les envois toutes les 30 secondes. Conservez ce volume à l’arrêt des services. Renseignez `MLFLOW_TRACKING_TOKEN` si le serveur exige un jeton. Pour une installation utilisant précédemment `/authority/quality.sqlite3`, lancez la commande suivante sur l’hôte de l’évaluateur une fois MLflow disponible. Elle se termine avec succès lorsque toutes les alertes de l’ancien journal ont été transmises.

```sh
docker compose --project-directory . --env-file /private/evaluator.env -f deploy/hospital/secure-evaluator.yaml run --build --rm --no-deps -e QUALITY_AUDIT_DB=/authority/quality.sqlite3 evaluator python -m workshop_ml.quality_audit --drain
```

## Échec, reprise et limites de sécurité

Chaque hôpital peut s’opposer à la diffusion. Une absence, une politique modifiée, une signature contradictoire ou une moyenne inattendue bloquent la diffusion. Examinez le journal local et l’expérience MLflow `aimer/model-quality`. Après un échec, conservez les preuves, corrigez la cause et inscrivez une nouvelle session avec un nouvel aléa. N’effacez jamais la trace de la ronde pour forcer une deuxième ouverture. Chaque ronde génère de nouvelles parts de clé.

Le circuit BGV de Lattigo traite des entrées en virgule fixe (valeur absolue maximale 32, échelle 2²⁰), par addition chiffrée et multiplication par un entier public. Chaque site fournit entre 1 et 1 000 000 d’exemples approuvés et au plus la moitié du poids effectif. L’entraînement par gradient se fait en clair à l’hôpital. ML-DSA-65 signe les messages. BGV repose sur des hypothèses liées aux réseaux euclidiens. Les tests fonctionnels portent sur des données synthétiques. Avant un usage hospitalier, une expertise cryptographique indépendante, des contrôles d’accès sur site et une validation clinique restent nécessaires.

TLS authentifie le coordinateur. Le test d’intégration chiffré emploie un certificat classique de test. Un hôpital qui souhaite aussi protéger le canal contre le déchiffrement quantique doit vérifier le protocole effectivement négocié et la protection du stockage réservé aux évaluateurs.

[Entraînement entre hôpitaux](federation.md) · [Modèle de sécurité de Lattigo](https://github.com/tuneinsight/lattigo/blob/v6.3.0/SECURITY.md) · [ML-DSA / FIPS 204](https://csrc.nist.gov/pubs/fips/204/final)
