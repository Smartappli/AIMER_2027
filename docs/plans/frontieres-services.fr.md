# Frontières d’exécution du portail, du catalogue et du parseur PDF

L’examen part du commit `6660cf7`. Il porte sur les dépendances nécessaires pour migrer les schémas, interroger le catalogue et traiter un PDF privé. Le portail Django, le service de connaissances et le processus PDF ont déjà des points d’entrée séparés. Les changements proposés concernent leurs contrats et la vérification des images livrées.

| Étape | Observation | Décision et critère de recette |
| --- | --- | --- |
| 1. Démarrage | Dans la configuration Compose centrale, `migrate` attend `pdf-parser` et `workspace-qdrant`. La passerelle d’objets attend à son tour la migration. Les deux services documentaires sont consommés par le portail. | Faire attendre la création des rôles PostgreSQL à la migration et vérifier l’état des deux services documentaires au démarrage du portail. Vérifier le graphe rendu par Compose et exécuter une migration isolée avec PostgreSQL. |
| 2. Contrat de recommandation | La recherche initiale et sa reprise construisent et décodent chacune l’appel à `/recommend`. Un objet JSON contenant `pdf_synthesis: null` peut déclencher une exception lors du calcul de l’état d’attente. | Donner à un adaptateur HTTP la responsabilité des requêtes et des champs d’état. Tester une réponse partielle compatible, une réponse invalide, une reprise en attente et la recherche institutionnelle quand le service public échoue. |
| 3. Image du parseur | La cible Docker `pdf-parser` hérite de l’environnement du portail. Ses deux fichiers applicatifs utilisent la bibliothèque standard et PDFium via `pypdfium2`. | Installer les dépendances du rôle depuis le verrou du dépôt. Comparer les distributions effectivement installées et vérifier que le portail conserve son mode d’extraction natif. |
| 4. Recette des images | Les tests Django exécutent le code du dépôt. Le Dockerfile copie individuellement plusieurs modules d’imagerie dans le portail. Une réussite depuis le dépôt ne vérifie donc pas la présence de ces fichiers dans l’image finale. | Construire les cibles de production et les exercer sans monter le code source. Charger les cartes et le profil dans le portail et extraire un PDF fictif via le socket du parseur. Faire exécuter la même recette par la CI. |
| 5. Conditions d’exécution | La relecture a relevé que la recette du parseur omettait les plafonds de ressources du déploiement. | Répéter l’extraction sous les plafonds de `compose.storage.yaml` de 512 Mio, 24 processus et un CPU. [Docker, limites de ressources](https://docs.docker.com/engine/containers/resource_constraints/) |

## Motifs et références

**Démarrage.** Compose distingue le démarrage d’un conteneur, la réussite de son contrôle de santé et l’achèvement d’une tâche ponctuelle. Le graphe peut exprimer la disponibilité de PostgreSQL, la fin de la création des rôles et les prérequis propres au portail. Chaque condition peut ensuite être contrôlée sur la configuration effective. [Docker, ordre de démarrage et conditions](https://docs.docker.com/compose/how-tos/startup-order/)

**Appels entre services.** Le modèle *Gateway* décrit par Martin Fowler regroupe les détails d’accès à un système externe derrière une interface adaptée à son appelant. Ici, la validation d’une réponse du catalogue et la traduction d’un échec en réponse du portail ont des responsabilités distinctes. HTTP 502 décrit le cas où une passerelle reçoit une réponse amont invalide. Le statut de reprise doit également respecter le contrat de suivi existant du navigateur. [Fowler, Gateway](https://martinfowler.com/articles/gateway-pattern.html) · [RFC 9110, section 15.6.3](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.6.3)

**Distribution et recette.** Docker permet de partager un étage de construction et de sélectionner une cible finale par rôle. uv peut installer un groupe depuis un verrou commun. Les recommandations Docker incluent la construction et le test des images dans la CI. Pour AIMER, l’extraction sur socket et le chargement des ressources du catalogue vérifient des dépendances concrètes de la livraison. [Docker, constructions multiétapes](https://docs.docker.com/build/building/multi-stage/) · [uv, sélection des groupes](https://docs.astral.sh/uv/concepts/projects/sync/#syncing-development-dependencies) · [Docker, tester les images en CI](https://docs.docker.com/build/building/best-practices/#build-and-test-your-images-in-ci)

## Contrat exercé entre le portail et le catalogue

L’adaptateur `website.catalogue_client` construit le POST de recommandation et, à la reprise, le GET de disponibilité. Il contrôle les types des états du classement, du guide et de la synthèse PDF. Les champs d’état peuvent être absents de la réponse initiale. Lors de la reprise, le catalogue doit fournir l’état du classement. Les vues Django gardent l’autorisation, la signature du ticket, les critères autorisés et le rendu dans la langue de la recherche.

| Réponse observée à la frontière | Comportement du portail |
| --- | --- |
| Objet JSON compatible, recommandation publique en attente | Le catalogue initial reste consultable et le portail délivre un ticket de suivi. |
| À la recherche initiale, JSON illisible, valeur autre qu’un objet ou type invalide pour la synthèse PDF ou un champ d’état | La recherche publique seule reçoit HTTP 502. Si une recherche privée autorisée aboutit, le portail présente son résultat avec l’avis d’indisponibilité publique. |
| Modèle en préchauffage au moment du suivi | Le portail répond HTTP 202 avec `Retry-After: 3`. Il attend avant de redemander les recommandations. |
| À la reprise, indisponibilité du service, JSON illisible, valeur autre qu’un objet, état du classement absent ou type invalide pour la synthèse PDF ou un champ d’état | Le portail répond HTTP 503. Le navigateur conserve la page qu’il affichait. |

Le test de contrat utilise le transport simulé de HTTPX pour inspecter les méthodes, les chemins, le JSON, l’en-tête `Prefer: respond-async` et les délais de lecture. Un test Django vérifie séparément le résultat privé lorsque la réponse publique est inutilisable. [HTTPX, transports de test](https://www.python-httpx.org/advanced/transports/#mock-transports)

## Dépendances mesurées dans l’image du parseur

Le portail et le parseur dérivent d’un même étage Python et Debian. La cible du parseur synchronise le groupe `pdf-parser` du verrou avec uv pendant la construction. Le processus conserve son utilisateur 65532, son point d’entrée et le socket `/run/aimer-pdf/parser.sock`. Le portail conserve `pypdfium2` pour l’extraction native.

| Mesure locale | Cible `pdf-parser` au commit `6660cf7` | Cible avec groupe dédié |
| --- | ---: | ---: |
| Distributions Python visibles avec `importlib.metadata` | 43 | 1 |
| Version de pypdfium2 | 5.15.2 | 5.15.2 |
| Taille de l’image selon `docker image inspect`, en Mo décimaux | 547,6 | 236,7 |

Les deux constructions locales ont utilisé la même image de base avec les racines de certificats du poste pour vérifier TLS. La taille indiquée décrit les images locales. Les couches partagées, le cache et la compression du registre influent sur l’espace supplémentaire et le volume de téléchargement.

## Vérification des livrables

La recette `tools.smoke_portal_images` lance les deux commandes de démarrage des images avec un volume de socket temporaire. Elle vérifie le profil d’exemple servi par Granian en HTTP, le rendu des quatre fiches françaises depuis les ressources embarquées et les empreintes des exports. Le portail obtient les deux pages attendues d’un PDF fictif par le socket puis par son extracteur natif. La CI construit les deux cibles depuis le Dockerfile du dépôt avant d’exécuter cette recette. [Commandes de recette](../../CONTRIBUTING.md#platform-tests)

Une migration sur une base PostgreSQL 19 vierge a enregistré `0019_review_recorded_at`. Dans le projet Compose isolé, seuls `postgres` et la tâche achevée `portal-db-roles` figuraient dans les services après la migration. Après reconstruction du catalogue de test, Chrome a également affiché les quatre fiches U-Net et U-Net++ pour ASU–Mayo et CVC-ColonDB. Leurs passages et les informations signalées comme manquantes ont été comparés aux exports JSON anglais.
