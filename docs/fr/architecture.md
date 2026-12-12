<a id="workshop-architecture"></a>

# Architecture de l’atelier

[English](../architecture.md) · **Français** · [Nederlands](../nl/architecture.md) · [Deutsch](../de/architecture.md)

AIMER2027 aide les médecins et les chercheurs à analyser des images, à entraîner un modèle entre hôpitaux et à retrouver l’article qui étaye un choix. Le trajet des données dépend de l’action. Une image déposée dans le portail rejoint le stockage chiffré. Une coupe Orthanc ou une image d’entraînement fédéré est lue à l’hôpital. Si la recherche en ligne est activée, arXiv et PubMed reçoivent les mots-clés publics saisis ou, si le champ est vide, un sujet prédéfini pour la tâche. Le service vérifie que tous les mots figurent dans son vocabulaire public avant l’envoi. La question locale reste dans l’établissement. [Guide de l’atelier](workshop.md)

<a id="service-map"></a>

## Carte des services

Un établissement peut héberger tout l’atelier ou raccorder un poste de calcul à un portail existant par HTTPS. Le navigateur affiche le présentateur 3D facultatif. Pour lire une réponse à voix haute, il utilise une voix installée sur le poste. [Installation à l’hôpital](hospital-installation.md) · [Présentateurs scientifiques](scientific-avatars.md)

Le diagramme montre quel composant lance une demande. Le groupe hospitalier est répété pour Alpha, Beta et Gamma. Les lignes pointillées montrent le déploiement natif Flower optionnel. Composez ces rôles ensemble pour le développement. Un déploiement institutionnel fournit ses propres supports de site, des identifiants, des limites de réseau et TLS. [Configuration de déploiement](../../compose.yaml) · [Installation et exploitation](exploitation.md)

```mermaid
flowchart LR
    accTitle: Services de l’atelier et circulation des données
    accDescr: Le portail relie propriétaires et workers. La passerelle transfère les objets. Les évaluateurs de chaque hôpital examinent les modèles. Le catalogue reçoit les descripteurs de recherche.
    users["Chercheurs et propriétaires d’espaces"]
    subgraph shared["Services partagés"]
        portal["Portail Django sur Granian ASGI"]
        pg[("PostgreSQL 19<br/>comptes, traitements et études")]
        records["Stockage médical<br/>et passerelle objet"]
        rust[("RustFS<br/>objets chiffrés")]
        release["Service de diffusion des modèles"]
        search["Service de recherche scientifique"]
    end
    subgraph site["Chaque hôpital participant"]
        worker["Worker d’imagerie"]
        data["Données locales ou PACS Orthanc"]
        review["Évaluateur indépendant<br/>et cas de validation privés"]
    end
    kms["KMS de l’établissement"]
    flower["Coordinateur Flower gRPC"]
    users --> portal
    worker -->|traitements et progression| portal
    worker -->|lecture| data
    worker -->|transferts autorisés| records
    portal --> pg
    portal -->|fichiers et résultats| records
    records --> rust
    records --> kms
    release -->|décisions| portal
    release -->|modèle figé| records
    release -->|évaluation| review
    worker -.->|empreintes signées| flower
    review -.->|contributions chiffrées et moyenne approuvée| flower
    portal -->|question scientifique| search
```

Le bloc de stockage regroupe deux accès au même mécanisme de chiffrement. Le portail traite directement les dépôts et les téléchargements du navigateur. Les nœuds de calcul et le service de diffusion utilisent `object-gateway` avec une autorisation signée de durée limitée, valable pour un objet et une méthode HTTP. Le stockage consigne dans PostgreSQL le résultat des lectures et des écritures. La passerelle consigne aussi le refus d’une autorisation signée utilisée avec la mauvaise méthode HTTP. Si l’autorisation manque ou si sa signature est invalide, elle renvoie 403 avant de créer une entrée `RecordAccess`. [Adaptateur de stockage et passerelle](../../website/medical_storage.py) · [Garde des clés et rétablissement](medical-records.md)

<a id="how-medical-records-are-encrypted-and-signed"></a>

## Chiffrement et signature des dossiers médicaux

Avant tout stockage dans RustFS, le portail et la passerelle scellent chaque image, masque, rapport de comptage ou point de contrôle. Les archives locales de jeux de données utilisent le même format. En version 1, l’en-tête lisible indique la version de clé et contient la clé du document sous forme chiffrée. Viennent ensuite les données chiffrées, la balise d’authentification et la signature institutionnelle. Les identifiants d’objet figurent dans cet en-tête lisible et doivent donc exclure les noms de patients et autres renseignements identifiants. [Mise en œuvre de l'enveloppe](../../website/envelope.py) · [Adaptateur de stockage](../../website/medical_storage.py)

| Mécanisme | Ce qu'il protège dans cette mise en œuvre |
| --- | --- |
| AES-256-GCM | Pour chaque objet, le service génère une clé de 32 octets et un nonce de 12 octets. L’intégralité du préfixe d’en-tête sert de données authentifiées supplémentaires. La balise de 16 octets détecte la modification des données chiffrées ou de l’en-tête associé. [NIST SP 800-38D](https://csrc.nist.gov/pubs/sp/800/38/d/final) |
| ML-KEM-768 | Le service encapsule un nouveau secret partagé avec la clé publique enregistrée de l’établissement. L’enveloppe conserve le chiffré d’encapsulation. En lecture, le KMS hospitalier retrouve le secret à l’aide de sa clé privée. [FIPS NIST 203](https://csrc.nist.gov/pubs/fips/203/final). |
| HKDF-SHA-384 et protection de la clé avec AES-GCM | HKDF dérive une clé de 32 octets du secret partagé, d’un nouveau sel de 48 octets, d’un libellé propre au format et des attributs canoniques de l’objet. Une seconde opération AES-GCM protège la clé du document avec son propre nonce de 12 octets et authentifie ces attributs. [RFC 5869](https://www.rfc-editor.org/rfc/rfc5869.html) |
| ML-DSA-65 | Une clé KMS distincte signe un libellé propre au format suivi de l’empreinte SHA-384 du préfixe d’en-tête, du contenu chiffré et de la balise GCM. La signature de 3 309 octets authentifie le service qui a scellé l’objet. L’approbation clinique fait l’objet d’un enregistrement séparé. [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) |
| Argon2id | Pour chaque nouveau mot de passe, Django enregistre une empreinte salée dont le calcul nécessite de la mémoire. Il la recalcule à la connexion et peut mettre à niveau une ancienne empreinte compatible après une authentification réussie. Les clés des documents sont générées indépendamment des mots de passe. [Configuration d'authentification](../../AIMER2027/settings.py). |

<a id="follow-one-image-through-the-envelope"></a>

### Du dépôt d’une image à sa lecture autorisée

1. **Sélection des clés de l’hôpital.** Le service consulte la version active pour cet espace, récupère les clés publiques auprès d’AWS KMS et vérifie leur ARN immuable, leur algorithme et leur empreinte SHA-256 dans le registre approuvé séparément. Le destinataire et le signataire correspondent ainsi aux clés validées par l’hôpital. [Principales inscriptions et opérations publiques](../../website/record_keys.py)
2. **Protection de la clé du document.** Le service génère une clé aléatoire de 256 bits. L’encapsulation ML-KEM fournit un secret partagé et un chiffré de 1 088 octets. HKDF dérive du secret, du sel et du contexte de l’objet la clé qu’AES-GCM utilise pour protéger celle du document. L’en-tête conserve l’encapsulation, le sel, les nonces et la clé protégée. Les clés privées restent dans le KMS. [Scellement et dérivation des clés](../../website/envelope.py)
3. **Chiffrement et signature.** AES-GCM chiffre l’image par blocs et authentifie le marqueur de format, la longueur de l’en-tête et son contenu intégral. Le contexte lie l’identifiant de l’espace, celui de la tâche, la fonction d’entrée ou de sortie et l’identifiant d’objet. Le service calcule l’empreinte SHA-384 du préfixe d’en-tête, de l’image chiffrée et de la balise, puis fait signer le libellé de domaine et l’empreinte par la clé de l’hôpital. L’envoi à RustFS intervient après la signature. [Enveloppe écrivain](../../website/envelope.py) · [Adaptateur de stockage](../../website/medical_storage.py)
4. **Vérification avant lecture.** Le demandeur fournit l’identité attendue de l’objet. Le service vérifie l’en-tête et la version de clé, demande la décapsulation au KMS, dérive la clé de protection et authentifie la clé du document. Il déchiffre dans un fichier temporaire privé et contrôle la balise GCM et la signature institutionnelle avec la clé publique enregistrée. L’appelant peut alors lire le fichier. Une image modifiée, un espace différent ou une clé publique substituée fait échouer le contrôle. Le service consigne l’issue de l’accès. [Lecteur et journal d'accès](../../website/medical_storage.py) · [Essais de tapage et de maintien croisé](../../website/test_medical_storage.py)

La passerelle vérifie également la validité de l’autorisation temporaire pour l’objet et la méthode HTTP demandés. Cette vérification d’accès complète celle de l’enveloppe stockée. Pendant le traitement, le service manipule les données en clair et les clés de travail. En production, protégez le stockage temporaire des dépôts, les volumes de travail et les transports réseau. [Configuration et déploiement de la passerelle](medical-records.md#trust-and-access)

**Rotation et récupération.** Les nouvelles écritures utilisent la version active de la clé. Une version retirée permet encore de lire les dossiers existants pendant leur migration. Une version révoquée est refusée, y compris pour les anciennes sauvegardes. AWS KMS assure la décapsulation et la signature avec les clés privées. Le portail utilise les clés publiques chargées par `cryptography` pour l’encapsulation ML-KEM et la vérification ML-DSA. L’établissement gère les autorisations KMS, la garde des sauvegardes et leur conservation. Pour restaurer un objet chiffré, il faut son registre et la version de clé privée correspondante. Les métadonnées PostgreSQL, le réseau, les sauvegardes et les volumes de traitement nécessitent leur propre protection. Les tests d’intégration couvrent le cycle de lecture et d’écriture, l’altération, la substitution d’espace, la rotation, la révocation et la restauration avec un KMS de test. [Procédure de récupération](medical-records.md) · [Tests d’intégration](../../website/test_medical_storage.py)

<a id="tenants-and-authority"></a>

## Espaces et autorisations

L’administration centrale utilise le domaine public. Chaque hôpital, centre de recherche ou université dispose d’un sous-domaine et d’un schéma PostgreSQL. Un service, un laboratoire ou une faculté peut disposer d’un espace rattaché à l’établissement, avec son propre propriétaire et ses membres. Une même personne peut ainsi avoir des droits différents sur `radiology.alpha.localhost` et `alpha.localhost`. `django-tenants` sélectionne le schéma d’après l’hôte. `django-tenant-users` partage l’identité du compte et détermine les droits dans l’espace sélectionné. Les sessions restent distinctes par espace. [Configuration Django](../../AIMER2027/settings.py) · [Établissements, services et équipes](workshop.md#institutions-departments-and-teams)

Les tables partagées du portail regroupent le registre des espaces, les tâches d’imagerie, les études entre établissements et les évaluations en aveugle. Chaque tâche appartient à l’espace qui l’a soumise. L’inscription à une étude et l’attribution des évaluations déterminent les droits entre sites. Les membres consultent le catalogue. Le propriétaire soumet les tâches, suit leur progression et télécharge les résultats autorisés. PostgreSQL héberge la file d’attente d’imagerie. L’application Celery peut exécuter des tâches configurées séparément en tenant compte de leur espace. [Modèles de portail](../../website/models.py) · [Baux d'emploi et champ d'application des travailleurs](../../website/jobs.py)

<a id="from-an-image-to-a-result"></a>

## D'une image à un résultat

1. **Soumettre.** Lors d’un dépôt, le portail scelle l’image et son masque éventuel avant de les stocker dans RustFS. Chaque objet reçoit une clé AES-256-GCM. ML-KEM-768 et HKDF-SHA-384 protègent cette clé, et ML-DSA-65 signe l’enveloppe. Pour une étude sur volume monté, le propriétaire choisit un jeu de données du site. Pour le comptage Orthanc, le portail scelle le descripteur de récupération et le nœud autorisé récupère les instances DICOM sur son site. [Dossiers chiffrés](medical-records.md) · [Connecteur Orthanc](orthanc.md)
2. **Attribuer la tâche.** Le nœud de calcul s’authentifie sur le domaine de son espace et indique son identité ainsi que le matériel disponible. PostgreSQL verrouille le nœud et une tâche compatible, puis attribue un périphérique avec un bail de cinq minutes. D’autres nœuds peuvent réserver d’autres périphériques en parallèle. Le bail est renouvelé toutes les 30 secondes. Le propriétaire voit la progression, les disponibilités matérielles et la file d’attente. À l’expiration du bail, une nouvelle tentative reçoit sa propre clé de sortie. Le nœud d’un établissement peut traiter certains dépôts d’équipe. Une équipe qui monte son propre jeu de données doit disposer de son propre nœud. [Horaire des appareils](federation.md#reserve-a-training-device) · [Contrats HTTP](exploitation.md#http-contracts)
3. **Calculer.** Pour la segmentation binaire, Albumentations transforme ensemble l’image et le masque. PyTorch entraîne un décodeur SMP avec un encodeur timm. Pour le comptage, Ultralytics traite les tuiles, puis le nœud fusionne les détections qui se chevauchent dans les coordonnées du plan d’origine. Un point de contrôle examiné et une paire image-masque alignée permettent aussi d’expliquer localement une segmentation. [Les flux de travail d'imagerie](workshop.md) · [Explications locales](model-validation.md#explain-a-case-locally)
4. **Consulter le résultat.** Le propriétaire peut lire le rapport JSON vérifié d’une tâche de comptage. Une tâche d’entraînement fige le modèle candidat pour permettre son examen indépendant. Les chercheurs peuvent suivre la décision et l’historique de validation depuis le même espace. [Validation du modèle](model-validation.md)

À chaque tentative, le nœud mesure le temps processeur, la mémoire résidente, la capacité du stockage temporaire et les entrées-sorties disponibles pour le processus. Il compte aussi les octets reçus de la passerelle et d’Orthanc dans le corps des réponses HTTP, ainsi que les octets de résultats envoyés à la passerelle. Le propriétaire voit la dernière mesure acceptée à côté de la progression. Les compteurs repartent de zéro à chaque nouveau bail. [Mesure des ressources et leur portée](observabilite.md#worker-resources-and-network-traffic)

Le propriétaire accède à **Activité de l’espace** depuis le tableau de bord. Chaque entrée identifie l’utilisateur et l’action, son statut HTTP et son temps de réponse. Un journal distinct consigne les vérifications et les opérations sur les dossiers médicaux. [Guide de l'espace de travail](workshop.md#follow-a-job)

<a id="cross-institution-training-and-release"></a>

## Entraînement entre établissements et diffusion des modèles

| Mode d'étude | D'où vient le modèle suivant |
| --- | --- |
| Adaptations individuelles | Chaque site invité entraîne sa propre version à partir du même modèle initial approuvé. |
| Entraînement successif | Le site suivant reçoit le point de contrôle dont le site précédent a autorisé la diffusion. |
| FedAvg géré par le portail | Les sites partent des mêmes poids au début de chaque tour. Le nœud de l’organisateur agrège les mises à jour approuvées, puis le portail planifie le tour suivant. |
| Flower gRPC natif | Le coordinateur reçoit les contributions chiffrées, les effectifs et la moyenne approuvée. Trois évaluateurs hospitaliers autorisent la diffusion. La démonstration locale explicite échange les poids en clair. |

Les images et annotations d’entraînement restent sur les volumes de leur établissement. Chaque évaluateur utilise un jeu de validation enregistré séparément. Avant la diffusion, le service vérifie la provenance de l’entraînement, l’intégrité et l’influence des mises à jour, les performances indépendantes et, le cas échéant, la reconstruction de l’agrégat. La diffusion reste suspendue pendant l’examen. Une mise en quarantaine bloque le téléchargement et la poursuite de l’entraînement. Le service consigne l’alerte sur le volume `quality-audit` pour la transmettre à MLflow dès que le suivi est disponible. [Organisation et échanges d’une étude](federation.md) · [Quatre contrôles avant la diffusion](model-validation.md#four-release-controls)

<a id="scientific-search-and-evidence"></a>

## Recherche scientifique et preuves

Pour chaque espace, le portail propose des bases de connaissances personnelles, de groupe ou partagées avec tout l’espace. Une question privée ne donne accès qu’aux passages autorisés dans la base choisie. PostgreSQL conserve les droits, les titres des sources, le texte chiffré et l’index de mots protégé par clé. Qdrant conserve dans des collections distinctes les trigrammes protégés par clé et, lorsque l’option est active, les vecteurs de passages BGE-M3 dans les coordonnées propres à la base. Les deux collections utilisent des identifiants opaques et des filtres par espace et par base. Avant de citer une phrase, le portail combine les classements, vérifie de nouveau les droits et contrôle l’enveloppe de la source. Une recherche combinée transmet au catalogue la tâche, le format de l’image, le type d’annotation, le point de vue et la langue. Si vous joignez un profil local, la catégorie d’annotation du profil remplace celle du formulaire. Si le profil contient un seul format d’image, ce format remplace aussi celui du formulaire. Le champ `data_status` signale notamment les annotations manquantes ou les grilles de masque et d’image mal alignées. Les contenus et questions privés restent hors du graphe des publications, des agents externes, des générateurs, des traces et des dossiers d’évaluation en aveugle. [Bases de connaissances sur l'espace de travail](knowledge.md#workspace-knowledge-bases)

### Routage des questions

Le service de recommandation choisit une route d’après les descripteurs de la demande. Le KAG vérifie les résultats liés dans une même fiche modèle–étude. Le CAG sélectionne des passages citables du guide méthodologique public et versionné. Les autres questions empruntent le RAG, qui consulte le catalogue avant la génération facultative. Le portail peut afficher la bibliographie pendant le chargement de MedGemma. La recherche dans les KB privées vérifie séparément le tenant et les droits du lecteur. [Exemples de routage et champs de la réponse](knowledge.md)

```mermaid
flowchart TD
    Q{"Question de recherche"} -->|Résultats liés dans une étude| KAG[KAG]
    Q -->|Question de méthode du guide| CAG[CAG]
    Q -->|Autres questions| RAG[RAG]
    RAG --> B["Catalogue public et bibliographie"]
    CAG -->|Sélection indisponible| RAG
    KAG --> B
    B --> A["Réponse sourcée"]
    CAG --> A
```

Le service de connaissances fonctionne sur Granian et utilise une base de données distincte PostgreSQL. Les flèches ci-dessous suivent la preuve de sa source à la réponse. Les chemins pointillés nécessitent un service externe ou privé configuré. [Déploiement des connaissances](../../compose.knowledge.yaml)

```mermaid
flowchart TB
    accTitle: Sources d’une recommandation de modèle
    accDescr: Le catalogue rassemble articles et concepts. Deux agents consultent les publications publiques. Les fiches et citations sont vérifiées avant de proposer des modèles.
    pg[("PostgreSQL<br/>articles, modèles, fiches et OMOP")]
    qd[("Qdrant<br/>vecteurs d’articles")]
    neo[("Neo4j<br/>graphe des articles et des termes")]
    cat["Agent du catalogue local"]
    words["Termes publics autorisés"]
    ax["Agent arXiv"]
    pm["Agent PubMed"]
    ev["Agent de vérification des preuves"]
    gen["Classement privé Ollama"]
    profile["Analyse des données sur site"]
    watch["Veille bibliographique"]
    fetch["Récupération du PDF par identifiant ou DOI"]
    archive[("RustFS · articles PDF")]
    index["Indexation des passages avec PDFium"]
    docling["Docling · reconnaissance de texte et tableaux"]
    answer["Modèles candidats, citations et état des sources"]
    pg --> cat
    qd --> cat
    neo --> cat
    profile -->|format et annotations disponibles| cat
    words --> watch --> fetch --> archive --> index
    index --> pg
    index --> qd
    index -->|pages choisies dans PostgreSQL| docling
    archive -->|PDF original vérifié par empreinte| docling
    docling -->|page, tableau, ligne, colonne et vérification| pg
    docling -->|vecteurs des passages reconnus| qd
    cat --> ev
    words -.-> ax
    words -.-> pm
    ax -.-> ev
    pm -.-> ev
    ev --> answer
    ev -.-> gen
    gen -.->|identifiants de modèles et citations vérifiés| answer
```

Le catalogue enregistre les métadonnées des publications dans PostgreSQL et les vecteurs d’articles dans Qdrant. À la demande, l’importateur Athena charge dans PostgreSQL le vocabulaire OMOP sous licence, dont SNOMED CT. L’indexeur projette une édition dans Neo4j et la publie après validation. L’agent du catalogue combine les classements lexical, vectoriel et par graphe. Les agents LangChain arXiv et PubMed interrogent leurs sources en parallèle avec les termes publics approuvés. Les questions privées restent locales. L’agent chargé des preuves rapproche les identifiants des articles de ceux des citations du catalogue et compare les fiches d’étude enregistrées à leur version approuvée. Un article découvert lors d’une recherche en ligne figure dans la réponse à cette recherche. Ses résultats restent à examiner. [Récupération, Athéna et récupération des graphiques](knowledge.md).

En cas de panne vectorielle, une recherche ordinaire peut encore fournir les résultats lexicaux et ceux du graphe disponible. Une évaluation en aveugle exige toutes les méthodes demandées et fige deux classements issus du même instantané. Trois hôpitaux notent les listes masquées avant que le portail révèle les méthodes. Les traces Langfuse facultatives contiennent les durées, l’état des sources, les nombres de résultats et les identifiants publics. [Évaluations aveuglées](knowledge.md#three-hospital-blinded-evaluation) · [Télémétrie de recherche](observabilite.md)

La veille recherche séparément les publications sur les thèmes configurés et transmet leurs identifiants au service d’acquisition des PDF via PostgreSQL. L’indexeur extrait les passages des PDF archivés, les associe aux pages et publie leurs vecteurs. Le catalogue distingue cette liste de lecture des preuves déjà examinées pour un modèle. Sur le site, l’outil d’analyse des images et des annotations fournit uniquement des descripteurs structurés lors d’une recherche. [Acquisition et indexation de PDF](knowledge.md#watch-retrieve-and-index-research-pdfs) · [Profilage des entrées](knowledge.md#profile-the-input-data-on-site)

<a id="operations-and-verification"></a>

## Opérations et vérification

Dans le déploiement Compose central, les migrations attendent la création des rôles en base. Le portail vérifie aussi la disponibilité du parseur PDF et de l’index vectoriel privé. La passerelle d’objets peut démarrer dès la fin des migrations. [Dépendances des services Compose](../../compose.yaml)

Le fichier principal Compose inclut la pile de connaissances. Le travail `migrate` prépare des schémas avant le démarrage du portail. Les cinq services de connaissances à long terme utilisent `unless-stopped`. Le profil `vocabulary` exécute l'importation d'Athéna à une prise, et le profil `tracking` fournit un serveur optionnel MLflow. Sauvegarder la base de données du portail, les objets chiffrés RustFS et le registre des clés dans le cadre de la politique de récupération institutionnelle. Pour la recherche scientifique, sauvegardez PostgreSQL et la collection correspondante Qdrant ensemble. La projection Neo4j peut être reconstruite à partir du catalogue et du vocabulaire publiés [Manuel d'exécution opérationnel](exploitation.md) · [Récupération des connaissances](knowledge.md#neo4j-projection-and-recovery)

CI vérifie l'isolement des locataires, le traitement d'images, la mise en quarantaine de modèles et la formation interhospitalière sur les données synthétiques. La couverture est mesurée pour les lignes et les branches. Le flux de travail d'imagerie conserve les résultats de référence par commit, y compris une expérience d'augmentation appariée et une carte d'occlusion du classificateur de cas. [Critères de référence pour l'imagerie](benchmark.md) · [État d ' avancement de la vérification et du déploiement](verification.md) · [Portails de couverture](../../CONTRIBUTING.md#coverage) · [Examen de la sécurité](security-review.md) · [Gouvernance de la recherche dans l'UE](governance.md)

[Agrégation chiffrée et garde des clés par trois hôpitaux](secure-aggregation.md).

[Première visite](first-visit.md) · [Annotation et segmentation assistée](image-annotation.md) · [Choisir un mode d’installation](hospital-installation.md) · [Vérifications et limites](verification.md)
