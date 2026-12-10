<a id="workshop-architecture"></a>

# Architecture de l’atelier

[English](../architecture.md) · **Français** · [Nederlands](../nl/architecture.md) · [Deutsch](../de/architecture.md)

AIMER2027 aide les médecins et les chercheurs à analyser des images, à entraîner un modèle entre hôpitaux et à retrouver l’article qui étaye un choix. Le trajet des données dépend de l’action. Une image déposée dans le portail rejoint le stockage chiffré. Une coupe Orthanc ou une image d’entraînement fédéré est lue à l’hôpital. La recherche bibliographique utilise le catalogue et les termes que l’utilisateur autorise à transmettre. [Guide de l’atelier](workshop.md)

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

La boîte de stockage représente deux points d'entrée au même code de chiffrement. Le portail gère les téléchargements et téléchargements de navigateur en cours. Les travailleurs et le service de main-d'oeuvre utilisent la méthode de signification séparée `object-gateway` avec une subvention signée, expirant pour un objet et HTTP. Le portail et la passerelle enregistrent les résultats d'accès dans PostgreSQL. [Adaptateur de stockage et passerelle](../../website/medical_storage.py) · [Garde des clés et rétablissement](medical-records.md)

<a id="how-medical-records-are-encrypted-and-signed"></a>

## Comment les dossiers médicaux sont cryptés et signés

Le portail et la passerelle de l'objet scellent chaque image, masque, rapport de comptage et point de contrôle du modèle téléchargé avant son entrée RustFS. La commande locale dataset archive utilise le même format pour les exportations de sites. Version 1 stocke un en-tête lisible avec la version clé et la clé de document enveloppée, suivie par la charge utile chiffrée, sa balise d'authentification et une signature institutionnelle. Les identificateurs d'objets font partie de l'en-tête, de sorte qu'ils doivent exclure les noms de patients et autres détails d'identification. [Mise en œuvre de l'enveloppe](../../website/envelope.py) · [Adaptateur de stockage](../../website/medical_storage.py)

| Mécanisme | Ce qu'il protège dans cette mise en œuvre |
| --- | --- |
| AES-256-GCM | Une nouvelle clé de document aléatoire 32-octet et 12-octet nonce chiffre chaque charge utile. Le préfixe d'en-tête complet est authentifié comme données supplémentaires. La balise 16-octet détecte les changements à l'en-tête du chiffre ou de la liaison. [NIST SP 800-38D](https://csrc.nist.gov/pubs/sp/800/38/d/final) |
| ML-KEM-768 | L'écrivain encapsule un nouveau secret partagé à l'institution inscrit clé publique. L'enveloppe stocke le chiffre encapsulation. À la lecture, l'institution KMS utilise sa clé privée pour récupérer le secret partagé [FIPS NIST 203](https://csrc.nist.gov/pubs/fips/203/final). |
| HKDF-SHA-384 et AES-GCM enveloppage des clés | HKDF dérive une clé d'emballage 32-octet du secret partagé, un sel frais 48-octet, une étiquette spécifique au format et les attributs de l'objet canonique. Une seconde opération AES-GCM enveloppe la clé de document avec son propre nonce 12-octet et authentifie ces attributs. [RFC 5869](https://www.rfc-editor.org/rfc/rfc5869.html) |
| ML-DSA-65 | Une clé de signature distincte KMS signe une étiquette spécifique au format suivie du digest SHA-384 du préfixe d'en-tête, du chiffrement et du GCM tag. La signature 3,309-octet authentifie le service de scellement institutionnel. L'approbation clinique est enregistrée séparément. [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) |
| Argon2id | Django stocke un haschich salé et dur à mémoire pour chaque nouveau mot de passe. Lors de la connexion, il recalcule le hachage pour vérifier le mot de passe, et peut mettre à niveau un hachage plus ancien pris en charge après une authentification réussie. Les clés de documents médicaux sont générées indépendamment des mots de passe [Configuration d'authentification](../../AIMER2027/settings.py). |

<a id="follow-one-image-through-the-envelope"></a>

### Suivez une image à travers l'enveloppe

1. **Choisissez les clés de l'hôpital.** L'auteur lit la version active de la clé pour le locataire. Il obtient les clés publiques de AWS KMS et vérifie chaque clé immuable ARN, algorithme et empreinte digitale SHA-256 sur le registre inscrit séparément. Cela lie le destinataire et le signataire aux clés approuvées par l'hôpital. [Principales inscriptions et opérations publiques](../../website/record_keys.py)
2. **Protégez la clé de document.** L'auteur génère une clé de document aléatoire 256-bit. ML-KEM l'encapsulation fournit un secret partagé et un chiffre encapsulation 1,088-octet. HKDF dérive la clé d'emballage du contexte secret, sel et objet. L'auteur enveloppe la clé de document avec AES-GCM. L'en-tête stocke l'encapsulation, le sel, les nonces et la clé enveloppée. Les KMS clés privées restent dans KMS. [Scellement et dérivation des clés](../../website/envelope.py)
3. **Encrypter et signer.** AES-GCM chiffre l'image en morceaux. Ses données supplémentaires authentifiées comprennent le marqueur de format, la longueur de l'en-tête et l'en-tête complet. Le champ d'application lie le locataire ID, emploi ID, input/output identificateur de rôle et d'objet. L'auteur hache le préfixe d'en-tête, l'image cryptée et le tag avec SHA-384, puis fait signer la clé de signature de l'hôpital par l'étiquette du domaine et digérer. RustFS ne reçoit l'enveloppe scellée qu'après la signature. [Enveloppe écrivain](../../website/envelope.py) · [Adaptateur de stockage](../../website/medical_storage.py)
4. **Vérifier avant de publier l'image.** Un lecteur fournit l'identité de l'objet attendu. Le service valide l'en-tête et la version de la clé, demande KMS de décapsuler, reproduit la clé d'emballage et authentifie la clé de document enveloppée. Il déchiffre dans un fichier temporaire privé, vérifie le tag GCM, puis vérifie la signature institutionnelle avec la clé de signature publique inscrite. C'est seulement alors que l'appelant peut lire le fichier. Une image modifiée, une portée différente du locataire ou une clé publique substituée échoue à la vérification. L'adaptateur de stockage enregistre le résultat. [Lecteur et journal d'accès](../../website/medical_storage.py) · [Essais de tapage et de maintien croisé](../../website/test_medical_storage.py)

La passerelle vérifie également une subvention expirante portée à l'objet appelant et à la méthode HTTP. Cette vérification d'accès est séparée de la vérification de l'enveloppe stockée. Le service tient temporairement des clés en texte clair et de travail pendant le traitement. Les déploiements de production nécessitent donc des bobines de chargement protégées, des volumes temporaires et des moyens de transport. [Configuration et déploiement de la passerelle](medical-records.md#trust-and-access)

**Rotation et récupération.** Les nouveaux écrits utilisent la version active de la clé. Une version retraitée peut ouvrir les enregistrements existants pendant qu'ils sont réscellés sous la nouvelle version. Une version révoquée est refusée, y compris pour les anciennes sauvegardes. L'adaptateur AWS KMS effectue une décapulation et une signature privées. Le moteur liboqs épinglé gère l'encapsulation publique et la vérification de signature. L'établissement contrôle KMS les autorisations, la garde de remplacement et la rétention. La restauration du chiffrement nécessite le registre correspondant et l'accès à la version de clé privée requise. PostgreSQL Les métadonnées, le transport, les sauvegardes et les volumes de traitement ont leurs propres exigences en matière de protection. Tests d'intégration exercice aller-retour, manipulation, remplacement du locataire, rotation, révocation et restauration avec un test KMS. [Récupérer le livre d'exécution](medical-records.md) · [Essais d'intégration](../../website/test_medical_storage.py)

<a id="tenants-and-authority"></a>

## Locataires et autorité

Le domaine public sert l'administration centrale. Un hôpital, un centre de recherche ou une université a son propre sous-domaine et PostgreSQL schéma. Un département, un laboratoire ou une faculté peut avoir un espace de travail pour enfants avec son propre propriétaire et ses membres. Par exemple, `radiology.alpha.localhost` et `alpha.localhost` peuvent donner à la même personne des permissions différentes. `django-tenants` sélectionne le schéma de l'hôte. `django-tenant-users` partage l'identité du compte et résout les permissions dans l'espace de travail sélectionné. Les séances sont spécifiques au locataire [Configuration de Django](../../AIMER2027/settings.py) · [Institutions, départements et équipes](workshop.md#institutions-departments-and-teams)

Les tables de portails partagées tiennent le registre des locataires, les emplois d'imagerie, les études interinstitutions et les bulletins de vote aveuglés. Les emplois portent leur propriétaire locataire. L'accès à tous les sites est régi par l'adhésion à l'étude et les affectations aux bulletins de vote. Un membre peut faire une recherche dans le catalogue. Le propriétaire de l'espace de travail soumet des emplois, voit les progrès et télécharge les résultats autorisés. La file d'attente d'imagerie vit dans PostgreSQL. L'application Celery est disponible pour des tâches configurées séparément [Modèles de portail](../../website/models.py) · [Baux d'emploi et champ d'application des travailleurs](../../website/jobs.py)

<a id="from-an-image-to-a-result"></a>

## D'une image à un résultat

1. **Soumettre.** Pour un téléchargement, le portail scelle l'image et tout masque avant d'écrire à RustFS. Chaque objet reçoit une clé AES-256-GCM. Les clés institutionnelles ML-KEM-768 et HKDF-SHA-384 protègent la clé du document, et ML-DSA-65 signent l'enveloppe. Pour une étude montée, le propriétaire sélectionne un ensemble de données du site. Pour le comptage Orthanc, le portail scelle un descripteur de récupération et le travailleur autorisé récupère les DICOM instances sur son site. [Enregistrements chiffrés](medical-records.md) · [Connecteur orthanc](orthanc.md)
2. **Claim.** Un travailleur authentifie son hôte locataire et signale son noeud et son matériel visible. PostgreSQL verrouille le noeud et un emploi admissible, puis attribue un appareil et un bail de cinq minutes. D'autres travailleurs peuvent réclamer des dispositifs indépendants en même temps. Le travailleur renouvelle son bail toutes les 30 secondes. Le propriétaire voit le progrès, la disponibilité du matériel et la file d'attente dans l'atelier. Un bail expiré permet une nouvelle tentative avec sa propre clé de sortie. Un travailleur parent peut traiter les téléchargements d'équipe admissibles. Un jeu de données d'équipe monté nécessite le propre travailleur de l'équipe [Horaire des appareils](federation.md#reserve-a-training-device) · [Contrats HTTP](exploitation.md#http-contracts)
3. **Computer.** Pour la segmentation binaire, Albumentations transforme chaque image et masque ensemble et PyTorch forme un décodeur SMP avec un encodeur timm. Pour le comptage, Ultralytics traite les tuiles d'images et le travailleur fusionne les détections en coordonnées source-plan. Des explications de segmentation au niveau des cas peuvent être générées localement à partir d'un point de contrôle examiné et d'une paire alignée image/mask. [Les flux de travail d'imagerie](workshop.md) · [Explications locales](model-validation.md#explain-a-case-locally)
4. **Retour.** Un travail de comptage terminé expose son rapport vérifié JSON au propriétaire. Un emploi de formation bloque le poste de contrôle du candidat pour un examen indépendant. Un utilisateur de recherche peut suivre la décision et l'historique de validation du modèle à partir du même espace de travail. [Validation du modèle](model-validation.md)

Lors de chaque tentative, le travailleur mesure le processus CPU, la mémoire résidente, la capacité du système de fichiers à gratter et le processus disponible I/O compteurs. Il compte également les HTTP octets du corps qu'il reçoit pour ce travail de la passerelle objet et Orthanc, et le résultat octets qu'il soumet à la passerelle. Le propriétaire voit le dernier échantillon accepté à côté de la barre de progression. Chaque nouveau bail commence de nouveaux comptoirs. [Mesure des ressources et leur portée](observabilite.md#worker-resources-and-network-traffic)

Le propriétaire peut ouvrir ** activité Espace de travail** sur le tableau de bord du locataire. Chaque entrée identifie un utilisateur et une action de portail nommée, son HTTP statut et le temps de réponse. Le journal d'accès aux objets médicaux enregistre séparément les résultats de la vérification et de l'entreposage. [Guide de l'espace de travail](workshop.md#follow-a-job)

<a id="cross-institution-training-and-release"></a>

## Formation et libération croisées d ' établissements

| Mode d'étude | D'où vient le modèle suivant |
| --- | --- |
| Adaptations individuelles | Chaque site invité forme sa propre version à partir de la même graine approuvée. |
| Formation successive | Le site suivant reçoit le point de contrôle précédent. |
| Gestion du portail FedAvg | Les sites s'entraînent à partir de la même graine ronde. L'organisateur regroupe les mises à jour approuvées, et le portail planifie la prochaine ronde. |
| Flower gRPC natif | Le coordinateur reçoit les contributions chiffrées, les effectifs et la moyenne approuvée. Trois évaluateurs hospitaliers autorisent la diffusion. La démonstration locale explicite échange les poids en clair. |

Des images et des annotations de formation restent sur leur site pour ces études. Chacun des trois évaluateurs utilise un système d'attente inscrit séparément. Les contrôles de libération vérifient la provenance de la formation, mettent à jour l'intégrité et l'influence, le rendement indépendant et la reconstruction globale, le cas échéant. Un examen en cours empêche la distribution. Les blocs de quarantaine sont téléchargés et l'entraînement continu. Le service publie l'alerte sur le volume `quality-audit` à fournir MLflow lorsque le suivi est disponible. [Structure et transports des études](federation.md) · [Quatre contrôles de libération](model-validation.md#four-release-controls)

<a id="scientific-search-and-evidence"></a>

## Recherche scientifique et preuves

Le portail offre trois champs de connaissances supplémentaires au sein de chaque locataire. Une question privée est répondue à partir des passages que l'appelant peut lire dans la base personnelle, de groupe ou d'espace de travail sélectionnée. PostgreSQL détient ses règles d'accès, ses titres sources, son texte chiffré et son index de mots clés. Deux collections Qdrant distinctes stockent les trigrammes à clé et, si la recherche sémantique est activée, les embeddings BGE-M3 dans des coordonnées propres à la base. Toutes deux utilisent des identifiants opaques et des filtres par tenant et par base. Le portail combine ces classements, revérifie l'accès et vérifie l'enveloppe source avant de citer une phrase. Le catalogue public ne reçoit que la tâche sélectionnée, le format d'image, le type d'annotation, la perspective de lecture et la langue lors d'une recherche combinée. Texte privé et questions restent en dehors du graphique de publication, agents externes, générateurs, traceurs et paquets d'examen aveuglés. [Bases de connaissances sur l'espace de travail](knowledge.md#workspace-knowledge-bases)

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

Le catalogue construit des métadonnées de publication dans PostgreSQL et publie des vecteurs d'articles denses à Qdrant. L'importateur sur demande Athena charge un vocabulaire autorisé OMOP, y compris SNOMED CT, dans PostgreSQL. L'indexeur graphique projette une édition dans Neo4j et ne la publie qu'après validation. L'agent de catalogue fusionne les classements lexical, dense et graphe. Les agents LangChain arXiv et PubMed font simultanément des recherches en utilisant des termes publics approuvés. Les requêtes privées restent locales. L'agent de preuve vérifie les revendications de l'étude par rapport aux passages en version, et un document en direct peut être jumelé à une citation par son identifiant canonique [Récupération, Athéna et récupération des graphiques](knowledge.md).

Une recherche ordinaire peut retenir les résultats du graphique lexical et disponible lors d'une panne de vecteur. Un panneau aveuglé nécessite les méthodes de récupération demandées et bloque deux classements à partir d'un seul instantané. Trois hôpitaux marquent des listes masquées avant que le portail ne révèle les méthodes. Facultatif Langfuse traces capture des temps, état de la source, dénombrements et identifiants publics. [Évaluations aveuglées](knowledge.md#three-hospital-blinded-evaluation) · [Télémétrie de recherche](observabilite.md)

La publication de la veille de fond IDs à l'opérateur de récupération PDF par PostgreSQL. L'indexeur consomme archivé PDFs, écrit des passages de page et publie leurs vecteurs. Le catalogue présente cette liste de lecture séparément des modèles examinés. Le profileur d'entrée du site lit les images locales et les annotations et ne fournit que des descripteurs d'étude structurés lors d'une recherche utilisateur. [Acquisition et indexation de PDF](knowledge.md#watch-retrieve-and-index-research-pdfs) · [Profilage des entrées](knowledge.md#profile-the-input-data-on-site)

<a id="operations-and-verification"></a>

## Opérations et vérification

Le fichier principal Compose inclut la pile de connaissances. Le travail `migrate` prépare des schémas avant le démarrage du portail. Les cinq services de connaissances à long terme utilisent `unless-stopped`. Le profil `vocabulary` exécute l'importation d'Athéna à une prise, et le profil `tracking` fournit un serveur optionnel MLflow. Sauvegarder la base de données du portail, les objets chiffrés RustFS et le registre des clés dans le cadre de la politique de récupération institutionnelle. Pour la recherche scientifique, sauvegardez PostgreSQL et la collection correspondante Qdrant ensemble. La projection Neo4j peut être reconstruite à partir du catalogue et du vocabulaire publiés [Manuel d'exécution opérationnel](exploitation.md) · [Récupération des connaissances](knowledge.md#neo4j-projection-and-recovery)

CI vérifie l'isolement des locataires, le traitement d'images, la mise en quarantaine de modèles et la formation interhospitalière sur les données synthétiques. La couverture est mesurée pour les lignes et les branches. Le flux de travail d'imagerie conserve les résultats de référence par commit, y compris une expérience d'augmentation appariée et une carte d'occlusion du classificateur de cas. [Critères de référence pour l'imagerie](benchmark.md) · [État d ' avancement de la vérification et du déploiement](verification.md) · [Portails de couverture](../../CONTRIBUTING.md#coverage) · [Examen de la sécurité](security-review.md) · [Gouvernance de la recherche dans l'UE](governance.md)

[Agrégation chiffrée et garde des clés par trois hôpitaux](secure-aggregation.md).

[Première visite](first-visit.md) · [Annotation et segmentation assistée](image-annotation.md) · [Choisir un mode d’installation](hospital-installation.md) · [Vérifications et limites](verification.md)
