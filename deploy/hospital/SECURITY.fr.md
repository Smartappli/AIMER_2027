# Plan de sécurisation du catalogue et du portail

## Ordre de mise en œuvre

La revue du 11 décembre 2026 porte sur le catalogue public, les documents de travail privés et le déploiement Compose. Les essais utilisent des données synthétiques. Le classement tient compte des composants activés par défaut et des données auxquelles ils accèdent.

| Étape | Décision technique et justification | Critère de vérification |
| --- | --- | --- |
| 1. Images livrées | Actualiser les paquets Debian lors de la reconstruction et contrôler les versions dans l’image finale. Une image de base en cache peut conserver des paquets déjà corrigés en amont. [Docker, bonnes pratiques de construction](https://docs.docker.com/build/building/best-practices/) · [Suivi de sécurité Debian](https://security-tracker.debian.org/tracker/) | Inventaire des paquets sur l’image reconstruite et démarrage du catalogue. |
| 2. Texte privé envoyé à Ollama | Vérifier les adresses IPv4 et IPv6 de la destination configurée et connecter le client à une adresse validée. Une seconde résolution lors de la connexion annulerait la garantie de la première. [OWASP, prévention des requêtes vers une destination indue](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html) | Aucun texte transmis pour une résolution refusée. Vérification du nom TLS et du modèle local sur le chemin autorisé. |
| 3. Bases PostgreSQL | Séparer l’identité d’administration des connexions applicatives. Les recherches, les écritures métier et la création de schémas hospitaliers demandent des privilèges différents. [PostgreSQL 19, attributs des rôles](https://www.postgresql.org/docs/19/role-attributes.html) | Vérification des rôles connectés, publication et lecture du catalogue, migration puis utilisation d’un établissement synthétique. |
| 4. Index vectoriels | Séparer les collections publiques et privées ainsi que leurs identifiants. Le portail crée des collections pour les espaces de travail. Cette opération exige le droit de gestion de l’instance Qdrant. [Qdrant, tableau des droits](https://qdrant.tech/documentation/security/#table-of-access) | Deux stockages et deux clés distinctes, réindexation des documents existants à partir des sources chiffrées. |
| 5. PDF privés | Confier le décodage à un processus isolé des identifiants médicaux, avec des limites de taille, de temps et de ressources. [OWASP, traitement des fichiers déposés](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) | Extraction d’un PDF synthétique, contrôle de l’utilisateur, du réseau et des montages du parseur. |
| 6. Connexion au portail | Limiter les essais par compte et consigner les échecs avec des attributs minimaux. Les utilisateurs sont partagés entre les établissements. [NIST SP 800-63B-4, § 3.2.2](https://pages.nist.gov/800-63-4/sp800-63b.html#throttle) | Limite partagée entre les points de connexion, reprise après le délai et absence de mot de passe dans le journal. |

## Recette d’établissement

### Images Debian Trixie

Les étapes d’exécution du portail et de l’imagerie actualisent les paquets via APT. La construction compare ensuite les versions avec l’ordre de Debian. Les versions minimales du 11 décembre sont `2.41-12+deb13u6` pour glibc, `3.5.10-1~deb13u1` pour OpenSSL et `1.5.7+dfsg-1+deb13u1` pour libzstd. Une version ultérieure satisfait aussi le contrôle. Le catalogue Compose utilise l’UID 65532 et un répertoire temporaire accessible en écriture. [glibc](https://security-tracker.debian.org/tracker/source-package/glibc) · [OpenSSL](https://security-tracker.debian.org/tracker/source-package/openssl) · [libzstd](https://security-tracker.debian.org/tracker/source-package/libzstd)

Pour une reconstruction de sécurité, utiliser `docker compose build --pull --no-cache portal knowledge`. Après redémarrage, la commande suivante vérifie les six paquets dans le conteneur effectivement servi, depuis la racine du dépôt sous un shell POSIX. Répéter avec le service `portal`. Ces seuils couvrent le constat daté. Un nouvel inventaire des avis Debian reste nécessaire lors des mises à jour suivantes.

```sh
docker compose images knowledge
docker compose exec -T knowledge sh < imaging/tools/check_debian_runtime.sh
```

### Passage en exploitation

#### Identité du portail et de la passerelle

L’image du portail utilise l’UID et le GID 65532. Compose retire les capacités Linux et interdit l’acquisition de nouveaux privilèges. Le groupe supplémentaire 65532 donne accès au socket PDF lorsque le portail utilise un autre UID. Sous Linux, l’installateur autonome utilise le propriétaire non privilégié du répertoire des clés si ce répertoire appartient déjà à un compte de service. [Docker, utilisateur du conteneur](https://docs.docker.com/build/building/best-practices/#user) · [Compose, groupes supplémentaires](https://docs.docker.com/reference/compose-file/services/#group_add)

Avant de basculer une installation existante, tester la lecture du registre et des certificats avec le compte du portail. Pour Compose manuel, `PORTAL_RUN_AS` accepte l’UID et le GID d’un compte de service existant. Si les fichiers appartiennent à root ou si Docker utilise une correspondance d’UID, attribuer l’accès en lecture au compte mappé sur les seuls fichiers nécessaires, ainsi que le droit de parcours sur leurs répertoires. Le montage des clés reste en lecture seule.

#### Tentatives de connexion

Les connexions par mot de passe du portail et de l’administration partagent une fenêtre de dix vérifications par compte sur quinze minutes. Ces deux valeurs sont un choix du projet. PostgreSQL sérialise la réservation des essais avant le calcul du hachage, y compris si plusieurs processus ou établissements reçoivent des requêtes. Un succès remet le compteur à zéro si aucune tentative plus récente n’a été réservée. Les identifiants absents suivent la vérification simulée habituelle de Django et ne créent aucune ligne en base. [NIST SP 800-63B-4, limitation par compte](https://pages.nist.gov/800-63-4/sp800-63b.html#throttle)

Le journal `aimer.security.login` distingue les vérifications échouées (`password_login.failed`) des essais limités (`password_login.limited`). Il contient une empreinte calculée avec une clé du portail pour rapprocher les événements. L’établissement peut agréger ces événements, choisir un seuil d’alerte et fixer la conservation du journal. Les contrôles par adresse au frontal et l’authentification multifacteur restent des mesures complémentaires à valider sur le site.

#### Extraction des PDF privés

Dans Compose, le portail envoie les octets au service `pdf-parser` par un socket Unix. Le service vérifie la taille avant de lire le document. Il exécute PDFium dans un processus enfant et borne la taille de la réponse. Le portail vérifie les passages et leurs numéros de page. Si le service est indisponible, le dépôt du PDF échoue avant son indexation. [OWASP, isolation du traitement des dépôts](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html)

Le conteneur utilise l’UID 65532, un système de fichiers racine en lecture seule, un répertoire temporaire en mémoire, une limite de 512 Mio et un délai de 45 secondes par requête. Le volume du socket est son seul volume persistant. Le pilote réseau `none` laisse uniquement le bouclage. Les déploiements natifs peuvent renseigner `WORKSPACE_PDF_SOCKET`. Avec la valeur vide, le processus local utilise un environnement réduit mais conserve les droits du compte du portail sur le système de fichiers. [Docker, réseau sans interface externe](https://docs.docker.com/engine/network/drivers/none/)

#### Migration des index vectoriels

Le service de publication attend que la sonde `/readyz` du Qdrant public réponde avec le statut HTTP 200. Le portail attend de même l’instance privée. Le service de publication utilise l’image construite pour `knowledge` afin que le code et les fiches chargés correspondent à l’API. Pour le catalogue seul, construire d’abord l’image avec `docker compose -f compose.knowledge.yaml build knowledge`. Ce déploiement ne charge pas la configuration du stockage privé. [Qdrant, sonde de disponibilité](https://api.qdrant.tech/api-reference/service/readyz)

Compose affecte au portail une instance `workspace-qdrant`, un volume et une clé dédiés. Seuls le portail et cette instance rejoignent le réseau interne `workspace-index`. La bibliographie conserve son instance et ses collections versionnées. L’indexation privée crée au besoin les collections lexicales et sémantiques. Qdrant réserve la création de collections au droit de gestion, ce qui motive la séparation des instances. [Qdrant, droits de gestion des collections](https://qdrant.tech/documentation/security/#table-of-access)

Pour migrer un site existant, suspendre les ajouts de documents privés, sauvegarder PostgreSQL, les clés médicales et l’ancien volume Qdrant, puis démarrer les nouveaux services. En Compose manuel, fournir une valeur aléatoire distincte pour `WORKSPACE_QDRANT_API_KEY`. Exécuter `docker compose exec -T portal python manage.py sync_workspace_knowledge --rebuild` avec le service de clés disponible. Une erreur laisse des sources en attente. Relancer la commande sans `--rebuild` pour reprendre. Vérifier la recherche et les citations avec un compte habilité avant de rouvrir les écritures. L’ancienne instance conserve les anciens index privés jusqu’à leur retrait par l’administrateur après validation de la migration et de la sauvegarde.

#### Comptes PostgreSQL

Avec l’installateur hospitalier, les commandes de maintenance dans un conteneur déjà lancé peuvent aussi utiliser `docker exec`. Retrouver son nom avec `docker ps --filter label=com.docker.compose.service=portal`, vérifier le projet de l’établissement, puis exécuter `docker exec NOM_DU_CONTENEUR python manage.py sync_workspace_knowledge --rebuild` lors de la migration de l’index privé.

Le portail et la passerelle se connectent avec `aimer_portal`. Le portail peut créer un schéma dans sa base pour ouvrir un établissement et migrer ses nouvelles tables. Les migrations générales et l’initialisation hospitalière utilisent une tâche distincte. Le rôle applicatif conserve un accès métier à plusieurs schémas de cette base. Les autorisations entre utilisateurs continuent donc à dépendre des contrôles du portail. [PostgreSQL, privilèges sur les bases, schémas et tables](https://www.postgresql.org/docs/19/ddl-priv.html)

Le catalogue utilise un compte commun, `aimer_kb_app`, pour l’API, la publication, la veille, le graphe, l’indexation et l’import Athena. Ces services peuvent lire, insérer, modifier et supprimer des données dans `kb` et `omop`. Ils utilisent les séquences et peuvent créer des tables temporaires pendant l’import. Une compromission de l’API pourrait donc modifier les résultats du catalogue. Les transactions de lecture de l’API limitent le parcours normal. La frontière de sécurité en base est celle du compte commun. [PostgreSQL, privilèges](https://www.postgresql.org/docs/19/ddl-priv.html)

La tâche `knowledge-db-roles` applique le schéma sous l’identité de maintenance et attribue les droits sur les objets existants et futurs. Le processus applicatif sérialise ses écritures avec le même verrou que cette tâche. Il ne crée ni schémas ni tables persistantes et ne possède aucun rôle d’administration. Le provisionnement vérifie les droits effectifs de création, les appartenances à d’autres rôles et la propriété des objets du catalogue. Le compte du portail hospitalier reste distinct. [PostgreSQL, privilèges par défaut](https://www.postgresql.org/docs/19/sql-alterdefaultprivileges.html) · [PostgreSQL, attributs de rôle](https://www.postgresql.org/docs/19/role-attributes.html)

Le [contrôle livré avec le déploiement](../postgres/check-knowledge-access.sql) ouvre une nouvelle connexion avec le mot de passe applicatif. Il consulte les privilèges effectifs dans une transaction en lecture seule et interrompt le démarrage si l’un des treize résultats diffère du résultat attendu.

| Opération vérifiée sur PostgreSQL 19 | Compte commun du catalogue |
| --- | --- |
| Lire, insérer, modifier et supprimer dans `kb.catalog` | Autorisé |
| Importer dans `omop.concept`, créer des tables temporaires | Autorisé |
| Créer un schéma ou créer un objet dans `kb`, `omop` ou `public` | Refusé |
| Tronquer `kb.catalog` ou déléguer le droit d’insertion | Refusé |
| Administrer le cluster, créer des rôles ou des bases, utiliser la réplication, contourner les règles de sécurité par ligne | Refusé |

Pour relire ces résultats sur un déploiement Compose en cours, exécuter depuis la racine du dépôt la commande suivante. [PostgreSQL, fonctions de vérification des privilèges](https://www.postgresql.org/docs/19/functions-info.html#FUNCTIONS-INFO-ACCESS-TABLE)

```sh
docker compose run --rm --no-deps -T knowledge-db-roles sh -ec 'PGUSER=aimer_kb_app PGPASSWORD="$KNOWLEDGE_APP_PASSWORD" exec psql -X -f /check-access.sql'
```

Avant la mise à niveau, sauvegarder les bases et le coffre. Pour Compose manuel, attribuer deux valeurs indépendantes à `PORTAL_DB_PASSWORD` et `KNOWLEDGE_APP_PASSWORD`, distinctes des mots de passe d’administration. L’installateur les crée dans le coffre chiffré, y compris à la première utilisation d’un ancien coffre. Les scripts sont transactionnels et peuvent être rejoués. Sur une installation ayant utilisé les anciens comptes de lecture et d’écriture, planifier une courte interruption pendant le redémarrage des services. Le provisionnement désactive les nouvelles connexions de ces anciens rôles dédiés et conserve les objets dont ils sont propriétaires. Les anciennes clés du coffre ne sont plus transmises à Compose.


#### Transport des passages privés

Les clients de synthèse et d’embeddings résolvent une fois le nom configuré par l’opérateur. Ils vérifient toutes les réponses avant de contacter une adresse, conservent le nom dans l’en-tête HTTP et dans la vérification TLS, et désactivent redirections et proxys d’environnement. Par défaut, ils acceptent le bouclage, les réseaux IPv4 privés et les adresses IPv6 locales uniques. `WORKSPACE_OLLAMA_NETWORKS` permet de limiter ces plages au sous-réseau de l’établissement ou à une adresse précise. Pour un trajet entre machines, configurer une origine HTTPS dont le certificat est approuvé par le portail. [OWASP, validation DNS](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html) · [HTTPX, extension SNI](https://www.python-httpx.org/advanced/extensions/#sni_hostname)

Avant le premier envoi de texte, le client consulte `/api/tags` et exige le modèle attendu, de taille positive et sans marqueur de modèle distant. Cette vérification repose sur les métadonnées déclarées par le serveur institutionnel. Si elle échoue, l’indexation sémantique reste en attente et la recherche conserve son parcours lexical. [Ollama, inventaire des modèles](https://docs.ollama.com/api/tags)

La mise en service nécessite de relever l’identifiant de l’image réellement démarrée, de vérifier les sauvegardes avant migration et de faire tester les parcours privés par un compte autorisé. L’équipe de l’établissement peut vérifier séparément son frontal HTTPS, ses alertes et l’authentification multifacteur des administrateurs avec son fournisseur d’identité. Les essais du dépôt ne mesurent pas ces contrôles d’exploitation.
