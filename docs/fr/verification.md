<a id="workshop-verification-and-deployment-status"></a>

# Vérification de l’atelier et état du déploiement

[English](../verification.md) · **Français** · [Nederlands](../nl/verification.md) · [Deutsch](../de/verification.md)

Ce bilan couvre les vérifications des 8 et 9 décembre 2026 pour l’atelier de recherche européen. Tous les benchmarks et les essais sur trois hôpitaux ont utilisé des données synthétiques. Les chiffres bibliographiques correspondent au catalogue installé à cette date.

| Domaine | Ce qui a été vérifié |
| --- | --- |
| Établissements et équipes | L’administrateur crée un espace pour un hôpital, un centre de recherche ou une université. Chaque équipe peut disposer de son propre sous-domaine, de membres et d’un propriétaire. Les tests simulent les hôpitaux Alpha, Beta et Gamma et vérifient les invitations, les droits sur les traitements, le journal des actions et l’attribution des tâches aux machines autorisées. [Guide des équipes](workshop.md) · [Tests d’intégration](../../website/test_teams.py) |
| Logiciels et versions | Le portail et le service d’imagerie ont chacun un manifeste `pyproject.toml` et un verrou `uv.lock`. Le portail utilise Python 3.15 et l’imagerie Python 3.15.2, y compris dans GitHub Actions. Granian sert l’application en ASGI. PostgreSQL 19, RustFS, `django-tenants`, `django-tenant-users` et `tenant-schemas-celery` assurent le stockage et la séparation des espaces. [Architecture](architecture.md) · [Sous-domaines locaux](exploitation.md) |
| Contrôles sur GitHub | Prek vérifie les dépendances et exécute Ruff, mypy, djLint et django-upgrade. Avant chaque push, Django et coverage.py vérifient les trois hôpitaux. Pour fusionner dans `main`, GitHub exige la réussite de prek, des tests Django et des tests d’imagerie et de comptage. Le seuil de couverture est de 90 % pour les lignes et de 90 % pour les branches. Dependabot recherche des mises à jour chaque jour. La règle de fusion automatique concerne les versions mineures et les correctifs admissibles. [Guide de contribution](../../CONTRIBUTING.md) · [Calendrier](../../.github/dependabot.yml) · [Licence AGPL-3.0](../../LICENSE) |
| Imagerie et performances | Les essais portent sur des images 2D et des coupes médicales. Un réseau SMP équipé d’un encodeur timm segmente les images. Albumentations applique la même transformation à l’image et au masque. Ultralytics compte les objets détectés. Un autre modèle timm classe les images en trois catégories. Le benchmark compare l’entraînement avec et sans augmentation sur les mêmes images de test et publie les résultats par classe, le temps de réponse, le débit et les ressources consommées. [Benchmarks](benchmark.md) · [Connecteur Orthanc](orthanc.md) |
| Entraînement entre hôpitaux | Chaque établissement peut entraîner le modèle partagé et conserver son résultat, transmettre son modèle au site suivant ou combiner les résultats avec Flower. Le test gRPC simule trois hôpitaux dans trois processus distincts. Avant la diffusion, le service contrôle la provenance, l’influence de chaque contribution, les performances sur un jeu indépendant et la concordance du modèle agrégé. Une contribution suspecte est mise en quarantaine et son alerte est journalisée pour MLflow. [Gestion d’une étude](federation.md) · [Critères de diffusion](model-validation.md) |
| Comprendre les résultats | Les exercices et l’aide existent en quatre langues. Pour expliquer une segmentation ou une classification, l’outil masque une région de l’image et mesure l’effet sur le résultat. Pour le comptage, il affiche la position et le niveau de confiance de chaque détection. Les essais utilisent des images synthétiques. La validation clinique nécessite des données représentatives des patients, des appareils et des sites visés. [Exercices et explicabilité](model-validation.md) |
| Recherche documentaire | PostgreSQL conserve les notices, les passages cités et le vocabulaire OMOP. Qdrant retrouve les passages similaires et Neo4j relie les termes et les études. Une recherche de « polyp segmentation » a renvoyé huit résultats du catalogue, quatre d’arXiv et quatre de PubMed. Les deux méthodes comparées à l’aveugle ont proposé chacune trois modèles. L’interface indique les sources consultées et les contrôles appliqués. [Recherche et évaluation](knowledge.md) |
| Articles et fiches de preuve | Le catalogue testé avec timm 1.0.32 contient 3 510 entrées et 231 références. Chacune des entrées cite une source, parfois commune à une famille, à une variante de poids ou à une méthode d’évaluation. TinyNeXt renvoie au DOI de l’éditeur. Sept fiches relues couvrent quatre modèles et cinq articles. Elles précisent la population, les annotations, les métriques et la validation externe quand l’article les documente. Les autres modèles restent à examiner étude par étude. [Mise à jour des références](knowledge.md#updating-the-timm-bibliography) · [Évaluation à l’aveugle](knowledge.md#three-hospital-blinded-evaluation) |
| Vocabulaire médical | L’import Athena vérifié contient 6 475 446 concepts OMOP et le vocabulaire SNOMED. Chaque établissement gère ses licences. Les jeux d’essai publiés sont synthétiques. [Import et vérification du vocabulaire](knowledge.md) |
| Suivi et garde des clés | Les propriétaires voient les ressources utilisées par leurs traitements et les actions enregistrées dans leur espace. Les tests couvrent le suivi MLflow et les traces Langfuse. Lors de l’essai local de recherche documentaire, Langfuse et la génération de texte étaient désactivés. Les dossiers médicaux utilisent AES-256-GCM, ML-KEM-768, HKDF-SHA-384 et ML-DSA-65. Un service de clés de test permet de vérifier la détection des modifications, l’isolement des équipes, la rotation, la révocation et la restauration des clés. [Suivi](observabilite.md) · [Chiffrement et signatures](architecture.md#how-medical-records-are-encrypted-and-signed) |

Les tests des bases de connaissances privées vérifient les accès personnels et de groupe dans trois hôpitaux. Ils contrôlent aussi le retrait d’un membre, le filtrage des résultats dans PostgreSQL et Qdrant, l’exactitude des citations et le comportement de la recherche lorsque Qdrant est indisponible. [Bases de connaissances privées](knowledge.md#workspace-knowledge-bases)

<a id="dependency-snapshot"></a>

## Versions et dépendances vérifiées

Prek vérifie les deux fichiers de verrouillage, recherche les clés privées et exécute `uv audit --locked` pour le portail ou l’imagerie lorsque le manifeste ou le verrou correspondant change. La commande `prek run --all-files` lance les deux audits. Le 9 décembre 2026, aucune vulnérabilité connue n’a été signalée parmi les 65 paquets du portail et les 243 de l’imagerie. L’audit signale aussi l’archivage de LangChain Community, qui fournit les connecteurs arXiv et PubMed.

La vérification du 9 décembre a porté sur 47 dépendances directes. Ultralytics passe à la version 8.4.231 et xmltodict à la version 1.1.1. Flower 1.45.0 exige une version de Starlette inférieure à 1.4, d’où la version 1.3.1 dans le verrou d’imagerie. La CI Linux vérifie aussi le programme d’agrégation avec govulncheck.

Le service d’imagerie utilise Python 3.15.2. Le déploiement Compose fixe PostgreSQL 19, Qdrant 1.20.3 et Neo4j Community 5.26.35. [Compose](../../compose.knowledge.yaml) · [uv.lock](../../imaging/uv.lock)

<a id="what-remains-the-institutions-responsibility"></a>

## Vérifications à effectuer dans chaque établissement

Avant d’utiliser des données de patients, l’établissement doit enregistrer ses propres clés, tester leur récupération avec les personnes habilitées, définir les droits et la durée de conservation des journaux, et valider chaque modèle dans la population visée. La fiche de preuve indique les résultats établis pour une étude donnée. Les trois hôpitaux peuvent aussi comparer les recommandations à l’aveugle, indépendamment de la décision de diffuser un modèle.

Le registre de gouvernance associe les principes FAIR, le CRA, DORA, NIS2, l’AI Act, le Data Act, le Data Governance Act et les règles belges sur les données de santé aux preuves disponibles et aux décisions à prendre. L’établissement détermine quelles obligations s’appliquent à l’usage prévu et qui valide la mise en service. [Registre de gouvernance](governance.md) · [Audit de sécurité](security-review.md) · [Récupération des clés](medical-records.md)

[Agrégation chiffrée et garde des clés par trois hôpitaux](secure-aggregation.md).

## Ce que démontrent les vérifications actuelles

| Question | Preuve et portée |
| --- | --- |
| Un débutant peut-il annoter ? | Chrome vérifie l’exemple, la sélection assistée, l’export et la réouverture du masque, l’annulation et les cadres de comptage. Un test DICOM vérifie l’orientation. Les annotations s’enregistrent sur le poste. L’attribution collaborative de cas, les cadres multiclasse et les contours 3D restent à développer. |
| Les trois hôpitaux peuvent-ils entraîner un modèle en privé ? | Le test Flower entraîne sur des images synthétiques locales pendant deux rondes. Il vérifie l’égalité des poids finaux, les trois consentements et la preuve de diffusion signée. Des tests négatifs couvrent la provenance invalide, l’absence d’un évaluateur, le rejeu et une somme incorrecte. Les évaluateurs sont de confiance. L’efficacité clinique et la certification post-quantique demandent des preuves distinctes. |
| Que vérifie l’installateur ? | Une répétition locale a créé un hôpital autonome et raccordé un second worker en HTTPS avec une autorité privée. Chrome vérifie les deux modes et les quatre langues. Le test du stockage utilise un service de clés de test. Le DNS réel, les accélérateurs physiques et le KMS ou HSM de l’établissement doivent être vérifiés sur place. |
| Que prouve une recommandation bibliographique ? | Elle renvoie à des passages publiés, aux limites connues et aux évaluations indépendantes. Les annotations ou validations externes absentes d’une étude restent signalées comme inconnues. L’acquisition des PDF utilise des sources directes autorisées. Une citation seule n’établit pas l’adéquation pour un patient. |

Sur le benchmark synthétique à trois hôpitaux, les contrôles ont détecté 31 incidents sur 48 (64,6 %) et signalé à tort 10 tours sains sur 48 (20,8 %). Ils ont détecté 19 incidents discrets sur 36 et 19 incidents coordonnés sur 24. Ces deux catégories se recoupent. Le succès du test de non-régression indique que le comportement de référence est préservé. Les incidents manqués et les fausses alertes demandent une évaluation indépendante sur la population visée.

Le test de transport utilise un petit réseau sur deux tours en TLS. Lors d’un essai local distinct, trois sites ont entraîné un U-Net SMP complet à encodeur timm ResNet-18 sur des images synthétiques différentes. Après plafonnement, leurs poids respectifs étaient de 2, 3 et 5. Les 14 328 209 valeurs de la somme déchiffrée correspondaient exactement au calcul de référence en virgule fixe. Chaque contribution chiffrée occupait 917 504 008 octets (environ 917,5 Mo). Chaque établissement doit mesurer les temps de transfert et la consommation de ressources sur son infrastructure, puis valider le modèle sur la population visée.

[Annotation](image-annotation.md) · [BGV / Flower](secure-aggregation.md) · [MLflow](observabilite.md) · [FAIR / CRA / DORA / NIS2 / AI Act](governance.md)
