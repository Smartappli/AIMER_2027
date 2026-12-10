<a id="scientific-search-and-the-athena-vocabulary"></a>

# Recherche scientifique et vocabulaire Athena

[English](../knowledge.md) · **Français** · [Nederlands](../nl/knowledge.md) · [Deutsch](../de/knowledge.md)

L'atelier répond à une question de sélection de modèles en trouvant des documents publics et en suivant les liens attribués aux modèles installés timm, SMP et Ultralytics. Le service du savoir possède sa propre base de données PostgreSQL 19. Elle détient des titres, des résumés, des identifiants, une attribution en amont, des informations disponibles sur la réutilisation, des modèles et des champs de citation. Qdrant détient un UUID et un vecteur dense pour chaque publication. Une base de données communautaire dédiée Neo4j stocke les bords de publication et de terminologie utilisés pour le graphiqueRAG local. Les bases de données institutionnelles et le magasin d'objets médicaux sont séparés.

<a id="choosing-models-for-a-study"></a>

## Choix de modèles pour une étude

Ouvrir **catalogue scientifique** et décrire ce que vous voulez mesurer. Sélectionnez la tâche, le format d'image et les annotations disponibles. Par exemple, entrez *Quels modèles pourraient segmenter les polypes colorectaux sur les images de la coloscopie?*, sélectionnez la segmentation, les masques 2D et pixel et approuvez en option `polyp segmentation colonoscopy` pour la découverte de littérature publique. Un identificateur de modèle est facultatif.

**Modèles à comparer** montre jusqu'à trois candidats avec une étude révisée pour le modèle de catalogue exact. Pour l'exemple ci-dessus, U-Net et U-Net++ ont une évaluation publiée CVC-ColonDB. Ses 380 images proviennent de 15 séquences. La source documente un ensemble de données tenu à jour. Pour établir l'indépendance entre les hôpitaux, il faut des preuves supplémentaires. Ouvrir le passage lié pour vérifier la population et les mesures propres à chaque modèle. [Étude révisée, PDF](https://arxiv.org/pdf/2006.11392v4#page=7)

La perspective de lecture modifie la question de suivi et met en évidence un domaine de la même étude. Les médecins voient la population, les chercheurs voient la validation externe, et les analystes des données voient les mesures déclarées. Le point de vue de l'équipe d'étude met en lumière les annotations. La fiche de preuve complète reste disponible dans chaque vue. Les études de classification sur ImageNet et les études de détection sur PASCAL VOC portent leurs étiquettes de population originales.

| Étape | Ce que l'atelier fournit |
| --- | --- |
| Clarifier la tâche | Questions en anglais, français, néerlandais ou allemand vérifier si les masques de pixel, les étiquettes d'image ou les boîtes de per-instance ou les polygones sont disponibles. Un type d'annotation inconnu donne une liste provisoire. Un type incompatible apporte une clarification. |
| Récupérer les études | La recherche locale accepte la question de recherche complète. PubMed recherche des termes approuvés dans les titres et les résumés. arXiv les recherche dans les résumés. Chaque agent peut élargir un résultat vide une fois. Les sources privées utilisent leur propre recherche de passage contrôlée par l'accès. |
| Comparer les candidats | Le générateur local optionnel utilise une procédure de comparaison spécifique à la tâche avec les dossiers publics fournis. Le serveur vérifie les identifiants cités. Une inscription sur une liste restreinte nécessite une étude révisée liée au modèle. Les termes reconnus des sujets sont appariés à la population examinée et aux annotations. Des sujets non reconnus et des populations non appariées peuvent quand même revenir à la bibliographie pour enquête. |

Les exposés font état d'une politique en matière de preuves. Un article trouvé dans la découverte en direct entre dans la liste de lecture. Un lien entre le modèle et l'étude est nécessaire avant que ses constatations puissent appuyer un candidat. Sept paires de modèles et d'études examinés couvrent actuellement quatre modèles. La liste restreinte exprime la pertinence d'une comparaison de recherche. Son ordre n'établit pas de supériorité sur une nouvelle cohorte.

<a id="profile-the-input-data-on-site"></a>

### Profiler les données d'entrée sur le site

Préparer un manifeste local avec une liste `cases`. Chaque cas a un chemin relatif `image` et éventuellement un `mask`, un niveau d'image `label` ou une liste `planes` de cases de référence dans le [format de référence de comptage](benchmark.md#evaluate-a-private-dataset). Exécutez cette commande dans l'environnement d'imagerie et joignez le résultat JSON au formulaire de catalogue scientifique.

```sh
uv run --locked python -m workshop_ml.input_profile /site/study/manifest.json > input-profile.json
```

Le profileur du site mesure le nombre d'images, leur format, les plages de largeur, la hauteur et le nombre de tranches, la couverture par annotation et l'alignement de la grille image-masque. Il utilise les mêmes lecteurs d'image et contrôle d'alignement que la formation de segmentation. Le résumé téléchargé n'accepte que le schéma en version et les agrégats numériques. Le portail envoie au catalogue le format d'image dérivé, la catégorie d'annotation et l'état de la revue. Un format mixte, des étiquettes de référence incomplètes ou des masques mal alignés entraîne un examen des données avant de suggérer des candidats à la formation. Les noms de classe, chemins, pixels et DICOM identificateurs restent sur place. L'exactitude des étiquettes et l'indépendance de la cohorte nécessitent une évaluation distincte.

<a id="watch-retrieve-and-index-research-pdfs"></a>

## Regarder, récupérer et indexer la recherche PDFs

PDFium indexe d'abord le texte natif. Docling gère les scans suspects et les tableaux cités par les cartes de preuve d'étude [Évaluation de l'extraction PDF](pdf-extraction.md).

Le service optionnel `literature-watch` maintient une bibliothèque commune de scientifiques réutilisables PDFs. Il fonctionne une fois au démarrage puis quotidiennement par défaut. Configurer `LITERATURE_OBJECT_ACCESS_KEY` et `LITERATURE_OBJECT_SECRET_KEY` pour le service dédié RustFS. Régler `UNPAYWALL_EMAIL` à un contact institutionnel pour permettre DOI un recul. Le portail utilise sa propre vérification d'adhésion pour servir archivé PDFs.

```sh
docker compose --profile literature-watch up -d --build knowledge knowledge-rustfs literature-watch document-indexer
docker compose logs literature-watch document-indexer
```

| Agent | Entrée et sortie |
| --- | --- |
| Veille littéraire | Recherche récente arXiv et les résultats PubMed pour les sujets publics configurés. Jusqu'à quatre résultats par fournisseur et sujet entrent dans une file d'attente PostgreSQL clé par publication ID. Les sujets par défaut couvrent la segmentation, la classification et le comptage. |
| Recherche d'articles | Vérifie les métadonnées de licence en version arXiv ou résout un PMID à l'ensemble de données officiel PMC Open Data. A DOI peut localiser des copies ouvertes supplémentaires via Unpaywall. L'agent récupère PDF octets sur HTTPS, les stocke sous leur digest SHA-256 en RustFS et enregistre la source URL et les preuves de licence. |
| Indexation des articles | Lis les octets stockés, vérifie le digest et extrait le texte dans un sous-processus délimité. PostgreSQL stocke des passages avec des numéros de page. Qdrant indexe les vecteurs de passage sous la projection active du catalogue. Les reconstructions de catalogue rendent les documents précédemment indexés admissibles au réindexation. |
| Docling traitement des pages | Sélectionne seulement les pages en attente à partir de l'index natif. Tesseract récupère du texte sur les pages raster. Le lecteur de tableau vérifie le numéro de table imprimé, la valeur métrique, la ligne du modèle, l'en-tête des colonnes et toute étiquette de cohorte par rapport à l'édition révisée. Une page échouée peut réessayer indépendamment. |

Ouvrir **Etude de preuves → Mesures déclarées** pour inspecter la page physique, le numéro de table imprimé, la ligne et la colonne pour chaque métrique. Les coordonnées commencent à un et incluent les lignes d'en-tête. La cellule se connecte à la page d'origine. Une confirmation Docling nécessite une correspondance exacte avec les coordonnées de l'édition révisée SHA-256 et du tableau. Les cellules ambiguës conservent leur citation examinée et reçoivent un drapeau d'examen. Les passages ordinaires OCR sont marqués dans les résultats de la recherche PDF.

La montre fait également la queue sur la publication révisée IDs pour l'acquisition sous licence. Pour une copie locale autorisée d'une édition révisée, la commande suivante vérifie ses tableaux et enregistre uniquement les observations métriques en PostgreSQL. Le local PDF reste en dehors de l'archive en texte intégral partagée.

```sh
docker compose --profile literature-watch run --rm -v "/site/papers:/papers:ro" document-indexer \
  python -m workshop_ml.pdf_enrichment --evidence-pdf /papers/article.pdf
```

L'image du travailleur comprend des données en anglais, en français, en néerlandais et en allemand OCR. Régler `DOCLING_OCR_LANGUAGES` sur un sous-ensemble de `eng,fra,nld,deu` séparé par des virgules. Les enregistrements natifs et sans texte existants sont revisités sur le prochain cycle d'indexation. `kb.pdf_enrichment` suit chaque page en attente et son erreur la plus récente `kb.metric_extraction` enregistre chaque vérification cellulaire par digest et coordonnées de document. [Définition des paramètres revus](../../imaging/evidence/study-cards.json)

Définir `LITERATURE_WATCH_TOPICS` pour les mots-clés publics séparés par des virgules et `LITERATURE_WATCH_INTERVAL` à secondes. La recherche est limitée au contrôle des résultats récents. Exécutez un cycle unique avec `docker compose --profile literature-watch run --rm literature-watch python -m workshop_ml.literature_watch --topic "polyp segmentation" --limit 4`. `LITERATURE_LIVE=0` pause l'acquisition. Les passages déjà indexés restent consultables localement.

La politique automatique de bibliothèque partagée accepte les copies CC0, CC BY et CC BY-SA. Le résolveur valide HTTPS destinations et redirige vers des hôtes savants configurés. Ajouter un serveur de dépôt institutionnel `LITERATURE_PDF_HOSTS` au besoin. Une page de connexion de l'éditeur ou une page non résolue DOI laisse l'article en attente d'accès. Le service récupère les copies manquantes après sept jours et les pannes transitoires après une heure au cours du cycle suivant. Chaque travailleur verrouille une file d'attente à la fois. La file d'attente conserve sa déconnexion entre les redémarrages. [licence arXiv](https://info.arxiv.org/help/license/index.html) · [Distribution et licences de PMC](https://pmc.ncbi.nlm.nih.gov/tools/pmcaws/) · [Service DOI non payant](https://unpaywall.org/products/api)

Dans le catalogue, rechercher un sujet et ouvrir **Passages de la bibliothèque de recherche PDF**. Chaque extrait montre sa page source et un lien vers l'archive PDF. Vérifier la conception de l'étude avant de mettre en place une carte modèle-étude. PDF seuls les mots-clés n'établissent jamais une méthode d'annotation, une validation métrique ou externe des performances d'un modèle. A PDF sans texte extractible est marqué `no_text`. Remontez le seau RustFS PostgreSQL et Qdrant ensemble. Les opérateurs peuvent inspecter les progrès réalisés PostgreSQL.

```sql
SELECT status, count(*) FROM kb.literature_watch GROUP BY status ORDER BY status;
SELECT pid, doi, license, sha256, indexed_at, last_error FROM kb.literature_watch ORDER BY seen_at DESC LIMIT 20;
```

<a id="workspace-knowledge-bases"></a>

## Bases de connaissances sur l'espace de travail

Connectez-vous au sous-domaine de votre hôpital ou de votre équipe et ouvrez **Catalogue scientifique → Bases de connaissances de l’espace**. Chaque membre peut créer une base **Personnelle** ou **Groupe**. Seul son créateur peut accéder à une base personnelle. Pour une base de groupe, le créateur choisit ses lecteurs parmi les membres actifs de l’espace. Seul le propriétaire actuel de l’espace peut créer et gérer une base **Tout l’espace**, que tous les membres peuvent consulter. Un utilisateur qui appartient à deux hôpitaux a des bases et des droits distincts dans chacun d’eux.

1. Nommez la base et fixez sa visibilité à la création. Dans une base de groupe, le créateur peut à tout moment ajouter ou retirer des lecteurs sous **Paramètres de la base de connaissances → Lecteurs du groupe**. Une fois la modification enregistrée, elle s’applique dès la prochaine ouverture de la base, consultation d’une source ou recherche.
2. Utilisez **Ajouter une source de recherche** pour saisir un titre et un texte de recherche que vous avez la permission de partager. Chaque source accepte jusqu'à 16,000 caractères et 64 passages. Utilisez un titre non-identifiant. L'enveloppe institutionnelle lie l'organisme immuable à son locataire, sa base de connaissances et son document UUID. Déplacer le chiffre dans une autre base invalide la vérification. PostgreSQL stocke le chiffre à côté des métadonnées sources. Fournir les mêmes clés institutionnelles utilisées pour les objets médicaux avant d'ajouter des sources. [Vérification du chiffrement et de la signature](architecture.md#how-medical-records-are-encrypted-and-signed)
3. Posez une question privée dans la base ou sélectionnez cette base dans le catalogue scientifique. Le portail fusionne les classements par mots, par trigrammes de caractères et, si elle est activée, par similarité sémantique avec BGE-M3. Seul le serveur d’embedding local reçoit la question ou le titre et le passage à encoder. Qdrant stocke des vecteurs de 1 024 dimensions dont les coordonnées sont transformées avec la clé de la base. La réponse cite jusqu’à trois phrases issues de sources accessibles au lecteur.
4. Ouvrez une citation pour vérifier le texte. Les demandes de sources et de recherche vérifient l'adhésion actuelle du locataire et l'accès à la base. Le retrait retire immédiatement une source des lectures, citations et recherches de mots. Un Qdrant non disponible laisse la recherche de mots disponibles. En attendant, le vecteur écrit et les purges peuvent être réétudiées en exécutant `python manage.py sync_workspace_knowledge` dans le portail. Utilisation `--rebuild` après restauration de la collection de vecteurs privés. Retirer une base vide après que ses retraits ont été traités.

Les lecteurs du groupe peuvent interroger la base et ouvrir les sources citées. Son créateur gère les lecteurs, ajoute ou retire les sources et peut révoquer un accès pendant une session. Chaque nouvelle requête vérifie les droits enregistrés, y compris l’ouverture d’un lien direct vers une citation. Pour modifier les lecteurs, ouvrez le sous-domaine de l’hôpital ou de l’équipe qui possède la base.

Pour activer la recherche sémantique privée, définissez séparément `WORKSPACE_EMBEDDING_URL` dans le portail. Utilisez l’adresse interne du serveur Ollama de l’établissement où `bge-m3:567m` est installé. Appliquez les migrations, puis lancez `python manage.py sync_workspace_knowledge` dans le portail pour indexer les sources existantes et reprendre les opérations en attente. Avec une adresse vide, la recherche par mots dans PostgreSQL et par trigrammes dans Qdrant reste active. En cas de panne de Qdrant, PostgreSQL peut encore fournir les résultats par mots.

Qdrant conserve des identifiants opaques de sources et de passages, le périmètre d’accès, les trigrammes sous forme de vecteurs creux protégés par clé et, si la fonction est activée, les vecteurs denses BGE-M3 transformés séparément pour chaque base. Protégez ces index comme des données dérivées confidentielles. Une restauration nécessite des sauvegardes cohérentes de PostgreSQL, du registre de clés et des vecteurs. [Extraction étendue](../../website/workspace_search.py) · [Essais d'isolement et de récupération à trois hôpitaux](../../website/test_workspace_knowledge.py)

<a id="how-retrieval-works"></a>

## Comment fonctionne la récupération

Le [diagramme de recherche scientifique](architecture.md#scientific-search-and-evidence) montre comment les magasins locaux, les deux agents publics et le générateur privé optionnel contribuent à une réponse.

1. Un nom d'architecture se résout directement au catalogue de modèles installé. Pour un sujet de recherche, PostgreSQL classe les titres et les résumés à l'aide d'une recherche en texte intégral. Qdrant recherche le même corpus avec une similarité cosine. L'indexation sémantique latente tire une base 64-dimensionnelle (ou moins de dimensions pour un petit corpus) de ces documents. Il fonctionne localement et n'a pas besoin d'identificateurs externes.
2. Avec un vocabulaire installé, le récupérateur résout les phrases, synonymes et codes normalisés par rapport OMOP. Neo4j exécute une traversée Cypher paramétrée. Un chemin peut suivre une mention directe, une relation immédiate SNOMED CT descendante ou une relation active `Maps to`. Il suit ensuite le document qui attribue la citation au modèle. La réponse expose la publication, les codes source et destination, la relation et la diffusion du vocabulaire. Une mention décrit le texte dans un document. Lisez son contexte avant de l'interpréter comme une preuve.
3. La fusion réciproque du rang combine les résultats lexical, vectoriel et graphe. Le graphique fournit un chemin local inspectable pour les questions centrées sur l'entité. Les résumés des communautés mondiales aborderaient une question différente, comme les thèmes de tous les documents. Le point de référence actuel évalue la récupération pour des questions de recherche individuelles [Modes de requête Microsoft GraphRAG](https://microsoft.github.io/graphrag/query/overview/) · [Recherche hybride Qdurant](https://qdrant.tech/documentation/search/hybrid-queries/)
4. L'agent de catalogue est accompagné d'agents de récupération distincts LangChain pour arXiv et PubMed. Chaque agent public peut élargir un résultat vide une fois, en utilisant la syntaxe arXiv abstraite ou la syntaxe PubMed Title/Abstract. Chacun d'eux a une échéance totale de 16-seconde. L'agent des preuves vérifie les résultats de l'étude en fonction du fichier source en version. Si une recherche topique manque de résultats examinés, le catalogue effectue des recherches sur des études et priorise les cartes vérifiées. Les découvertes publiques apparaissent sous leur fournisseur avec des liens canoniques.

L'agent de preuve marque une citation de catalogue lorsque la recherche en direct retourne les mêmes arXiv ID ou PMID de sa part. Cela montre comment la publication a été trouvée. Les preuves de validation proviennent de la population et les résultats documentés dans la carte d'étude. Un nouveau papier doit être relié à un modèle curé avant de pouvoir appuyer une recommandation.

### Routage automatique des recommandations

`/recommend` utilise le RAG par défaut et indique l’agent choisi dans `route`. Une question comme *Quels modèles pour segmenter des polypes en coloscopie avec une validation externe et un score de Dice ?* active le KAG. Il recherche le sujet dans le catalogue et l’ontologie, puis vérifie que la même fiche d’étude documente chaque critère pour ce modèle. Une métrique nommée exige une cellule de tableau citée. La réponse conserve les limites de validation décrites par l’étude et donne accès à la bibliographie quand les preuves manquent.

Une fois `OLLAMA_URL` renseigné, la synthèse RAG et le CAG utilisent par défaut le modèle local MedGemma 2 26B. Knowledge précharge le modèle 26B en arrière-plan au démarrage et le garde en mémoire entre les requêtes. `OLLAMA_PRELOAD=0` active le chargement à la demande. Installez-le sur le serveur Ollama avec `docker compose exec ollama ollama pull medgemma2:26b`. `OLLAMA_MODEL` permet de choisir un autre modèle installé. Une question comme *Comparer Dice et IoU* peut utiliser le CAG. Son guide public couvre Dice, l’IoU, la précision et le rappel dans les quatre langues du portail. Ollama reçoit le guide versionné comme préfixe réutilisable et les noms normalisés des métriques. Le portail présente les passages cités. `guide.cached_tokens` indique combien de jetons Ollama déclare avoir réutilisés, ou `null` si le moteur ne fournit pas cette mesure. En cas d’indisponibilité ou de sélection invalide, le service revient au RAG et précise le motif dans `cag_status`. La recherche simple, les comparaisons en aveugle et les bases privées suivent leurs circuits habituels. [Passages du guide](../../imaging/evidence/method-guide.json) · [API de génération Ollama](https://docs.ollama.com/api/generate)

Sur un serveur CPU à mémoire limitée, `OLLAMA_CPU_REPACK=0` peut réduire le coût du démarrage. Le modèle 26B accède aux poids par projection mémoire et génère un jeton pour vérifier sa disponibilité. Le portail envoie `Prefer: respond-async`. Avec le préchargement activé, chaque requête attend au plus une seconde le classement. La bibliographie reste visible et les consultations suivantes retrouvent le même calcul sur les preuves publiques. L’inférence en arrière-plan est plafonnée à 90 secondes. Les clients synchrones de l’API gardent un délai de classement de 40 secondes. Si Ollama redémarre pendant cette vérification, le portail continue à interroger le service après les deux premiers échecs. Chaque nouvelle tentative est espacée de trois secondes. Un troisième échec consécutif renvoie `unavailable`.

Une question générale comme *ulcères en coloscopie* emprunte le RAG. Si la cible ne correspond à aucune population vérifiée, le modèle reçoit une liste abrégée de populations étudiées ou de titres de publications publiques. Les références intégrales restent consultables. `no_selection` indique que le modèle n’a retenu aucun choix étayé. `advice.status=insufficient_evidence` indique que les fiches d’étude ne permettent pas d’établir l’adéquation à la cible demandée.

Le délai s’applique à chaque requête du catalogue. Avec `warming`, la bibliographie disponible s’affiche immédiatement. Tant que la page reste ouverte, le portail consulte `/modeles/synthese/` avec un jeton signé lié à l’utilisateur et au tenant, puis actualise la réponse publique. Les résultats des KB privées restent affichés. Le temps entre le clic et la synthèse comprend le chargement du modèle. Le suivi s’arrête à l’expiration du jeton signé après 300 secondes. Si le modèle charge encore, relancez la recherche pour obtenir un nouveau jeton. La [procédure d’exploitation à l’hôpital](hospital-installation.md#local-inference) décrit l’installation, le diagnostic et le test à froid.

<a id="verify-a-running-search"></a>

## Vérifier une recherche en cours

Se connecter sur un sous-domaine hospitalier et ouvrir ** Catalogue scientifique**. Sélectionnez **Segmentation** et entrez `polyp segmentation` dans **Mots-clés de recherche publique**. Pour inspecter la même réponse, ouvrez un shell Python dans le service en cours d'exécution avec `docker compose -p aimer -f compose.knowledge.yaml exec knowledge python` et entrez cet exemple.

```python
import httpx

query = {
    "q": "Which models could segment colorectal polyps on colonoscopy images?",
    "goal": "segmentation", "format": "2d", "annotations": "masks", "audience": "researcher",
    "lang": "en", "public_query": "polyp segmentation colonoscopy",
}
response = httpx.post("http://127.0.0.1:8010/recommend", json=query, timeout=45)
response.raise_for_status()
answer = response.json()
print({key: answer[key] for key in ("catalog_status", "vector_status", "graph_status", "generation_status")})
print([(source["source"], source["status"], len(source["publications"])) for source in answer["literature"]])
print(answer["advice"]["status"], [entry["model"] for entry in answer["advice"]["candidates"]])
```

| Champ de réponse | Interprétation |
| --- | --- |
| `advice` | `candidates`, `provisional`, `needs_annotations` ou `insufficient_evidence`, plus la question de suivi et les études citées. |
| `catalog_status` | `ok` signifie PostgreSQL répondu. Le résultat peut contenir zéro modèle correspondant. |
| `vector_status` | `ready` signifie que la branche dense est terminée. `not_requested` est normale pour les recherches de modèles directs. Lorsque Qdrant n'est pas disponible, le service conserve PostgreSQL les résultats et les chemins d'ontologie disponibles. |
| `graph_status` | `ready` indique une traversée d'ontologie publiée. `no_match` signifie que le vocabulaire ne contient aucun terme actif correspondant. `pending`, `no_vocabulary` et `unavailable` identifient des conditions opérationnelles distinctes. |
| `literature` | Chaque fournisseur en direct déclare `ok`, `busy`, `unavailable` ou `local_only`. Une liste vide est attendue lorsque la recherche en direct est désactivée ou qu'aucun sujet public n'a été demandé. |
| `generation_status` | `warming` indique le démarrage du modèle ou un classement en cours. `applied` désigne une sélection validée par le serveur. `no_selection` conserve la bibliographie après une sélection vide. `disabled` signale une génération désactivée et `unavailable` un échec. `not_requested` s’applique au KAG et aux demandes sans candidat à classer. |

Les comparaisons aveuglées et les parcours de référence nécessitent les méthodes de recherche demandées. Une panne Qdrant lors d'une requête topique empêche le service de créer une comparaison réduite sous le nom de la méthode complète. Pour la télémétrie, vérifiez la trace indépendamment dans votre projet configuré Langfuse [Configuration des traces](observabilite.md#langfuse-traces).

<a id="input-and-output-safeguards"></a>

## Garanties d'entrée et de sortie

Le portail envoie un CSRF-protected POST à la recherche. Le service des connaissances valide les noms de champs, les types, les longueurs, le texte normalisé et les choix énumérés avant d'appeler des outils ou de commencer à tracer. Il rejette les clés dupliquées, les requêtes surdimensionnées et les identifiants reconnaissables tels que les adresses e-mail. Les utilisateurs devraient entrer les descripteurs de recherche seulement. La correspondance des motifs ne peut pas établir que le texte clinique libre a été anonymisé.

Seules les phrases composées entièrement de termes scientifiques approuvés peuvent atteindre les services publics de littérature. Une phrase contenant un terme inconnu reste dans la récupération locale. Les noms de modèles et les valeurs locales `q` restent locaux. Une recommandation sans mots clés publics peut utiliser un sujet public prédéfini pour sa tâche. Régler `LITERATURE_LIVE=0` pour une opération hors ligne. En RAG, le générateur local sélectionne des identifiants de modèles et de publications parmi les preuves retrouvées. En CAG, il sélectionne des identifiants de passages du guide public. Le serveur fournit les conseils affichés et résout les liens. Langfuse enregistre les périodes, les dénombrements, l'état de la source et les identifiants publics.

<a id="study-evidence"></a>

## Preuves de l'étude

Expand **Study providence** ci-dessous une publication pour voir les annotations, la population, les mesures déclarées et la validation externe pour ce modèle exact et l'étude. Chaque recherche rapportait des liens vers un court passage source, une version de publication et PDF page. La première version contient sept paires de modèles–études examinés dans cinq articles. Il comprend des ensembles de données distincts dans le même document et des résultats de modèles séparés sur le même ensemble de données. Une relation non examinée ou un champ sans papiers est marqué explicitement. Un point de repère sur un ensemble de données invisible n'établit que le champ d'application décrit dans sa source.

Pour effectuer une autre étude, ajoutez sa version de publication, les localisateurs de pages, les courts extraits, le modèle exact de catalogue, l'identificateur d'étude et quatre champs à `imaging/evidence/study-cards.json`. Utiliser `null` pour un champ manquant dans les passages examinés. Reconstruisez le catalogue avec `python -m workshop_ml.catalog` dans l'environnement de la connaissance. PostgreSQL relie chaque carte à son modèle et à sa publication et l'inclut dans l'empreinte digitale du catalogue. Par exemple, les cartes CVC-ColonDB identifient les lignes de référence U-Net et U-Net++ distinctes. [PraNet, tableau 2](https://arxiv.org/pdf/2006.11392v4#page=7)

<a id="three-hospital-blinded-evaluation"></a>

## Évaluation à trois hôpitaux aveugles

Dans l'administration centrale de Django ouverte **Évaluations des recommandations blindées**, choisissez **Add**, entrez des mots-clés de recherche et une tâche, et sélectionnez trois hôpitaux distincts. Un panneau gèle jusqu'à trois candidats par méthode dans un seul PostgreSQL instantané. La comparaison utilise la recherche locale lexicale et vectorielle pour une liste, et la recherche assistée par graphe avec examen des données de l'étude pour l'autre. Le panel stocke l'édition source et les deux listes de candidats. Les découvertes en direct et les classements générés optionnels sont exclus de cette comparaison.

Membres de l'hôpital ouverts **Catalogue scientifique → Évaluations des recommandations aveugles** sur leur propre sous-domaine. Chaque hôpital voit A et B dans un ordre stable et randomisé. Les trois missions comprennent les deux ordres possibles. Les évaluateurs voient les noms de modèles, les études et les passages. Ils notent la pertinence et l'appui des preuves de 1 à 5. Chaque hôpital et chaque examinateur peuvent soumettre une fois par panel. Après la troisième présentation, chaque hôpital participant voit les méthodes et leurs scores moyens. Ces notes mesurent l'évaluation des recommandations par les évaluateurs.

<a id="import-a-licensed-athena-dump"></a>

## Importer une décharge d'athéna sous licence

Utiliser une exportation institutionnelle d'Athéna comprenant SNOMED CT. Un administrateur ayant les droits applicables télécharge le ZIP vers stockage privé. L'importation accepte le ZIP tel que livré ou un répertoire de fichiers extraits TSV. Il diffuse cinq OMOP CDM 5.4 tables de vocabulaire: `VOCABULARY`, `CONCEPT`, `CONCEPT_SYNONYM`, `CONCEPT_RELATIONSHIP` et `CONCEPT_ANCESTOR`. Il lit les en-têtes, valide la présence d'un vocabulaire actif SNOMED daté, enregistre sa libération et SHA-256 empreintes digitales, et reconstitue les mentions de papier public dans une transaction PostgreSQL. Une erreur retourne le remplacement. D'autres tables cliniques et de vocabulaire dans l'exportation sont en dehors de ce schéma de recherche. Les identificateurs de langue source restent dans `omop.concept_synonym`. La couverture linguistique dépend de l'exportation [CDM 5.4 de l ' OHDSI](https://ohdsi.github.io/CommonDataModel/cdm54.html) · [Athéna](https://athena.ohdsi.org/) · [Licences SNOMED](https://www.snomed.org/get-snomed)

Valeur de l'offre indépendante `KNOWLEDGE_DB_PASSWORD`, `QDRANT_API_KEY` et `NEO4J_PASSWORD` via l'environnement de déploiement. Les services de connaissance peuvent commencer indépendamment du portail. Utilisez le même nom de projet Composez lors du démarrage de l'atelier complet.

```sh
docker compose -p aimer -f compose.knowledge.yaml up -d --build knowledge-graph-index
```

La connaissance API, indexeur graphique, PostgreSQL, Qdrant et Neo4j utiliser les `unless-stopped` la politique de redémarrage. Après un redémarrage Docker, utilisez `docker compose -p aimer -f compose.knowledge.yaml ps` pour vérifier leur état et répéter le [vérification de recherche en cours](#verify-a-running-search) pour confirmer que le catalogue et l'ontologie publiés sont disponibles.

Pour une seule archive entrante, définissez `ATHENA_EXPORT_DIR` dans un répertoire existant (par exemple `D:/OMOP` sur Windows). L'importateur le monte en lecture seule, attend une stable ZIP avec un répertoire central lisible, valide l'entrée pendant la diffusion et sort après l'importation. Conserver uniquement le produit ZIP prévu dans cette boîte de réception. Exécutez la même commande avec `--force-recreate athena-import` pour une version ultérieure.

```sh
docker compose -p aimer -f compose.knowledge.yaml --profile vocabulary up -d athena-import
docker compose -p aimer -f compose.knowledge.yaml logs -f athena-import
```

Pour sélectionner un fichier explicite ou un répertoire extrait dans le montage, exécutez l'importateur directement.

```sh
docker compose -p aimer -f compose.knowledge.yaml run --rm athena-import python -m workshop_ml.terminology /athena/vocabulary.zip
docker compose -p aimer -f compose.knowledge.yaml exec knowledge-postgres psql -U aimer_knowledge -c 'SELECT version, imported_at, fingerprint FROM kb.vocabulary_release'
```

Conserver les sauvegardes des archives et des bases de données dans le stockage sous licence. Tailler le volume de données PostgreSQL pour les tableaux, index WAL non compressés et l'espace temporaire. Les ports de conteneurs sont internes. Utilisez un réseau protégé et des connexions cryptées pour le déploiement inter-hôtes. Pour une reconstitution de catalogue, lancez `python -m workshop_ml.catalog` dans le conteneur de connaissances. La publication passe à la nouvelle collection Qdrant après le téléchargement vectoriel et la validation des métadonnées. La collection précédente reste lisible par des demandes déjà en cours. Sauvegarder PostgreSQL et Qdrant ensemble. Les opérateurs peuvent supprimer les collections remplacées ou interrompues `aimer_papers_*` après avoir confirmé le nom actif dans `kb.catalog`, drainant les lecteurs et vérifiant une sauvegarde.

<a id="neo4j-projection-and-recovery"></a>

## Neo4j projection et récupération

Le service `knowledge-graph-index` concilie le catalogue et les empreintes du vocabulaire une fois par minute. Elle ne publie que le graphique nécessaire au corpus d'articles. Les nœuds de modèle, de papier et de concept ont des identificateurs d'édition. `CITES` et `MENTIONS` relient les preuves, et `HAS_CHILD` et `MAPS_TO` supportent l'expansion à un hub. La cartographie des dates de validité et les vérifications actives du concept s'appliquent au moment de la requête. PostgreSQL fournit des noms, des champs de citation et des renseignements sur la divulgation.

```mermaid
flowchart LR
    Model["Modèle"] -->|CITES| Paper["Article"]
    Paper -->|MENTIONS| Concept["Concept"]
    Parent["Parent"] -->|HAS_CHILD| Concept
    Source["Source"] -->|MAPS_TO| Concept
```

Le service écrit une nouvelle édition Neo4j, vérifie chaque lot, puis publie sa ID en `kb.graph_release`. Une construction interrompue laisse intacte la dernière édition publiée. Le récupérateur n'utilise une édition que lorsque les deux empreintes correspondent. S'il est en attente ou indisponible, les API rapports `graph_status` et se poursuit avec PostgreSQL et Qdrant. Les recherches directes sur les modèles n'ont pas besoin du graphique. Utiliser `docker compose exec knowledge python -m workshop_ml.graph` pour se rapprocher immédiatement. Conserver le volume de données Neo4jS privé. Un volume Neo4j manquant peut être régénéré à partir d'un catalogue et d'un vocabulaire restaurés PostgreSQL. Les anciennes éditions peuvent être retirées après avoir vidé les lecteurs et vérifié `kb.graph_release`. [API de requête Neo4j](https://neo4j.com/docs/query-api/current/query/)

<a id="compare-retrieval-over-time"></a>

## Comparer la récupération dans le temps

L'imagerie CI publie `benchmark-recherche/run.json` par commit. Il contient le rappel@5, le grade réciproque, la per-query IDs et la latence, l'empreinte du corpus et la libération du vocabulaire. La suite d'intégration utilise cinq jugements bibliographiques publics et trois cas terminologiques fabriqués pour le synonyme, la hiérarchie et la cartographie transversale. Utiliser les jugements approuvés et indépendants de chaque établissement pour évaluer l'utilisation de la recherche clinique. Pour un catalogue installé, lancez une référence avec vos propres JSON cas à partir du répertoire d'imagerie.

```sh
uv run --locked --extra rag python -m benchmarks.retrieval --cases benchmarks/retrieval_reference.json
```
L’artefact `benchmark-knowledge-routing` couvre 12 scénarios en anglais, français, néerlandais et allemand, répétés trois fois chacun. Il vérifie la bibliographie et l’abstention du RAG par défaut, les candidats reliés aux études par le KAG et les passages du glossaire cités par le CAG. Un deuxième rapport vérifie que quatre requêtes simultanées conservent la bibliographie et ne déclenchent qu’une inférence de classement. PostgreSQL, Qdrant et Neo4j utilisent des données de test isolées. Les réponses HTTP d’Ollama sont contrôlées pour rendre le test reproductible. Les temps de chargement et de génération du modèle se mesurent sur le matériel déployé.

<a id="updating-the-timm-bibliography"></a>

## Mise à jour de la bibliographie timm

Lorsqu'une requête de retrait de dépendance modifie la version timm, exécutez ce qui suit dans `imaging/`. Communiquez les fichiers de preuves actualisés sur la même branche que la broche et le fichier de verrouillage. Le rafraîchissement lit la documentation en amont marquée, résout les documents nouvellement cités arXiv et conserve l'éditeur vérifié DOIs pour des architectures telles que TinyNeXt. CI construit le catalogue hors ligne et vérifie que chaque modèle installé a une citation.

```sh
uv sync --locked --extra rag --python 3.15.2
uv run --locked --extra rag python tools/refresh_literature.py --catalog-only
```
