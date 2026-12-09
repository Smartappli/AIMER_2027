# Comment trois hôpitaux ouvrent un seul modèle commun

[English](../secure-aggregation.md) · **Français** · [Nederlands](../nl/secure-aggregation.md) · [Deutsch](../de/secure-aggregation.md)

Imaginons qu’Alpha, Beta et Gamma souhaitent apprendre à partir de leurs images respectives. Chaque hôpital entraîne chez lui une copie du même modèle initial. Un modèle contient des nombres appelés poids. Le coordinateur peut additionner les poids chiffrés et les multiplier par des effectifs publics. Les trois évaluateurs hospitaliers doivent donner leur accord pour ouvrir la somme. À effectifs égaux, si les hôpitaux proposent 2, 4 et 6 pour un poids, le poids commun vaut 4.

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

```sh
python -m workshop_ml.secure_round peer
```

## Échec, reprise et limites de sécurité

Chaque hôpital peut s’opposer à la diffusion. Une absence, une politique modifiée, une signature contradictoire ou une moyenne inattendue bloquent la diffusion. Examinez le journal local et l’expérience MLflow `aimer/model-quality`. Après un échec, conservez les preuves, corrigez la cause et inscrivez une nouvelle session avec un nouvel aléa. N’effacez jamais la trace de la ronde pour forcer une deuxième ouverture. Chaque ronde génère de nouvelles parts de clé.

Le circuit BGV de Lattigo traite des entrées en virgule fixe (valeur absolue maximale 32, échelle 2²⁰), par addition chiffrée et multiplication par un entier public. Chaque site fournit entre 1 et 1 000 000 d’exemples approuvés et au plus la moitié du poids effectif. L’entraînement par gradient se fait en clair à l’hôpital. ML-DSA-65 signe les messages. BGV repose sur des hypothèses liées aux réseaux euclidiens. Les tests fonctionnels portent sur des données synthétiques. Avant un usage hospitalier, une expertise cryptographique indépendante, des contrôles d’accès sur site et une validation clinique restent nécessaires.

[Federation](federation.md) · [Lattigo security model](https://github.com/tuneinsight/lattigo/blob/v6.2.0/SECURITY.md) · [ML-DSA / FIPS 204](https://csrc.nist.gov/pubs/fips/204/final)
