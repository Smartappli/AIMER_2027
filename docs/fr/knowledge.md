<a id="scientific-search-and-the-athena-vocabulary"></a>

# Recherche scientifique et vocabulaire Athena

[English](../knowledge.md) · **Français** · [Nederlands](../nl/knowledge.md) · [Deutsch](../de/knowledge.md)

Pour comparer des modèles de timm, SMP ou Ultralytics, le catalogue retrouve les publications publiques et vérifie leur lien avec les modèles installés. Sa base PostgreSQL 19 conserve titres, résumés, identifiants, provenance, informations de réutilisation et références. Qdrant associe un UUID et un vecteur dense à chaque publication. Une instance dédiée de Neo4j Community relie publications et concepts terminologiques pour la recherche locale par graphe. Les bases des établissements et leur stockage d’objets médicaux restent séparés.

<a id="choosing-models-for-a-study"></a>

## Choix de modèles pour une étude

Dans le **Catalogue scientifique**, décrivez ce que vous voulez mesurer. Choisissez la tâche, le format des images et le type d’annotation disponible. Pour chercher des études sur la segmentation de polypes colorectaux en coloscopie, choisissez « Segmentation », des images 2D et des masques par pixel. Vous pouvez aussi autoriser la recherche publique des mots-clés `polyp segmentation colonoscopy`. Le nom d’un modèle est facultatif.

La rubrique **Modèles à comparer** propose jusqu’à trois modèles pour lesquels une étude a été vérifiée. Ainsi, U-Net et U-Net++ ont tous deux été évalués sur les 380 images issues de 15 séquences de CVC-ColonDB. L’article indique que ce jeu était réservé au test. Il faudrait d’autres éléments pour conclure à l’indépendance des hôpitaux. Ouvrez le passage cité pour vérifier la population étudiée et les résultats de chaque modèle. [Étude vérifiée, page 7](https://arxiv.org/pdf/2006.11392v4#page=7)

Le point de vue choisi influe sur la question suivante et sur les informations mises en avant. Les médecins voient d’abord la population étudiée, les chercheurs la validation externe, les analystes les mesures rapportées et l’équipe d’étude les annotations. La fiche de preuve complète reste accessible dans chaque vue. Les études de classification sur ImageNet et de détection sur PASCAL VOC conservent le libellé de leur population d’origine.

| Étape | Ce que l'atelier fournit |
| --- | --- |
| Clarifier la tâche | Le portail demande, dans la langue choisie, si vous disposez de masques par pixel, d’étiquettes par image, de boîtes ou de polygones par objet. Si les annotations sont inconnues, la liste reste provisoire. Si elles sont incompatibles avec la tâche, le portail demande une précision. |
| Retrouver les études | La recherche locale reçoit la question complète. PubMed recherche les termes publics approuvés dans les titres et résumés, arXiv dans les résumés. Chaque agent peut élargir une fois sa recherche si elle ne donne aucun résultat. La recherche dans les sources privées respecte les droits du lecteur sur les passages. |
| Comparer les candidats | Le générateur local, s’il est activé, compare les résultats publics selon la tâche. Le serveur vérifie chaque identifiant cité. Pour retenir un modèle, il exige une fiche examinée pour ce modèle précis. Il recherche les termes reconnus dans le titre, la description des annotations et celle de la population pris ensemble. Il vérifie séparément que le type d’annotation demandé convient à la tâche. Consultez la fiche pour vérifier si la population convient à votre étude et quelles annotations ont été utilisées. Certaines informations peuvent manquer. Si aucun candidat ne convient, la bibliographie reste consultable. |

Un article découvert en ligne apparaît dans les références de la réponse. La veille alimente séparément la collection de PDF. Pour proposer un modèle à la comparaison, le catalogue exige aussi un lien vérifié entre l’article, l’étude et ce modèle précis. Le registre contient huit couples modèle–étude vérifiés pour quatre modèles et cinq publications. Leur ordre dans la liste ne permet pas de prédire lequel sera le plus performant sur votre cohorte.

### Lire les résultats des recherches publiques

Sous le nom d’une source, ouvrez **Stratégie de recherche** pour consulter l’expression initiale, son éventuel élargissement, les filtres de la source et le résultat de chaque tentative. Une réponse peut provenir du cache. Une sélection vide indique que le portail n’a aucune notice à afficher pour cette tentative. Si la source était occupée ou la réponse indisponible, le nombre de résultats est inconnu. Après une réponse de PubMed, **Poursuivre cette recherche dans PubMed** ouvre l’expression publique enregistrée avec le format d’URL documenté par PubMed. [Aide PubMed, lien permanent](https://pubmed.ncbi.nlm.nih.gov/help/#get-permalink)

Chaque tentative demande jusqu’à quatre notices à la source. La vérification des métadonnées et le dédoublonnage peuvent réduire le nombre affiché. Ce nombre décrit la sélection du portail. L’affichage de l’expression propre à chaque source reprend la recommandation de l’item 8 de PRISMA-S. Pour documenter une recherche systématique, relevez le total des notices identifiées pour chaque source, comme le recommande l’item 15 de PRISMA-S. L’API arXiv distingue le total des correspondances et le nombre de notices de la page renvoyée. [PRISMA-S, items 8 et 15](https://doi.org/10.1186/s13643-020-01542-z) · [Manuel de l’API arXiv, §3.3.1](https://info.arxiv.org/help/api/user-manual.html#331-feed-metadata)

### Comparer les résultats d’une même étude

Recherchez `unet` dans le catalogue de segmentation. Lorsque deux modèles disposent de valeurs vérifiées dans la même colonne d’un tableau publié pour la même étude, un comparatif apparaît. Il conserve la métrique et les variantes des auteurs. Suivez le lien de la légende du tableau pour lire la page source, puis ouvrez la fiche pour vérifier la population et les limites de validation. ASU–Mayo rapporte l’IoU en pourcentage. CVC-ColonDB distingue le Dice moyen et l’IoU moyenne. [ASU–Mayo, tableau 3](https://arxiv.org/pdf/1807.10165v1#page=7) · [CVC-ColonDB, tableau 2](https://arxiv.org/pdf/2006.11392v4#page=7)

Si la question précise une métrique et demande une validation externe, le tableau présente uniquement cette métrique pour les études retenues.

<a id="profile-the-input-data-on-site"></a>

### Examiner les données d’entrée à l’hôpital

Pour un premier essai, choisissez **Télécharger un exemple fictif de profil (JSON)**. Joignez le fichier et vérifiez-le avec l’objectif **Segmentation**. Le rapport indique un masque pour deux images d’entraînement. Le cas de validation sans pseudonyme rend le recoupement entre les deux partitions non évaluable.

La couverture donne le nombre d’images avec l’annotation attendue sur le nombre d’images analysées. Pour le comptage, elle porte sur les images avec des annotations d’instances. Pour un profil v2 ou v3, les dimensions et la couverture concernent uniquement l’entraînement. Les formats mixtes, les masques désalignés en segmentation et les annotations manquantes peuvent apparaître ensemble.

Choisissez **Vérifier le profil sans rechercher** avant de saisir votre recherche. Le bilan apparaît sur le portail et vos sélections restent en place. Pour rechercher ensuite, sélectionnez à nouveau le profil et ressaisissez vos éventuels mots-clés ou votre modèle. Si une base privée est sélectionnée, saisissez sa question privée, puis choisissez **Rechercher**.

Le formulaire accepte un seul profil JSON agrégé v1, v2 ou v3, de 4 096 octets au maximum. Si le fichier est refusé, le message près du sélecteur indique la correction à apporter. Les choix structurés valides restent sélectionnés pendant que vous remplacez le fichier.

Préparez un manifeste local contenant une liste `cases`. Pour chaque cas, indiquez le chemin relatif `image` et, selon la tâche, un `mask`, une étiquette `label` pour l’image entière ou une liste `planes` de boîtes de référence. Lancez la commande dans l’environnement d’imagerie, puis joignez le fichier JSON obtenu au formulaire du catalogue. [Format des références de comptage](benchmark.md#evaluate-a-private-dataset)

```sh
uv run --locked python -m workshop_ml.input_profile /site/study/manifest.json > input-profile.json
```

L’outil local mesure le nombre d’images, leurs formats, les plages de dimensions et de nombres de coupes, la couverture des annotations et l’alignement des masques sur les images. Il utilise les mêmes lecteurs et contrôles d’alignement que l’entraînement de segmentation. Le résumé transmis n’accepte que le schéma versionné et des données numériques agrégées. Le portail envoie au catalogue l’état `data_status` et la catégorie d’annotation déduite du profil, qui remplace celle du formulaire. Il remplace aussi le format du formulaire si le profil contient un seul format d’image. Des formats hétérogènes, des annotations incomplètes ou des masques mal alignés imposent d’examiner les données avant de recommander un modèle à entraîner. Les noms de classes, chemins de fichiers, pixels et identifiants DICOM restent sur place. L’exactitude des annotations et l’indépendance de la cohorte nécessitent des vérifications distinctes.

#### Comparer les groupes de patients avant la modélisation

Préparez un manifeste distinct par partition. Dans le champ `patient` de chaque cas, indiquez un pseudonyme local sous forme de texte. Employez le même pseudonyme pour une personne dans tous les fichiers comparés. Fournissez l’un des deux manifestes facultatifs ou les deux.

```sh
uv run --locked python -m workshop_ml.input_profile /site/train/manifest.json --validation-manifest /site/validation/manifest.json --test-manifest /site/test/manifest.json > input-profile.json
```

Les formats et annotations du profil portent sur les images d’entraînement. Pour chaque partition fournie, le rapport de version 2 ajoute les nombres de cas, de pseudonymes distincts et de cas sans pseudonyme. Pour chaque paire de partitions, il compte les pseudonymes communs. Le catalogue affiche ces agrégats localement. Les profils de version 1 restent lisibles.

Pour chercher les copies, ajoutez `--compare-files` à la commande qui compare les manifestes. Le profil de version 3 indique dans `file_overlaps` combien de contenus distincts apparaissent dans chaque paire de partitions. L’outil lit intégralement les fichiers image sur place et conserve leurs empreintes SHA-256 en mémoire le temps du calcul. Examinez les copies avant l’évaluation. Zéro signifie qu’aucune copie exacte n’a été détectée. Un réencodage peut masquer une copie. Les profils antérieurs ne renseignent pas ce contrôle.

Pour repérer des images dont seules les métadonnées diffèrent, ajoutez `--compare-pixels /site/review/pixels.json` à la commande avec plusieurs manifestes. Choisissez un nouveau fichier dans un répertoire local existant. `pixel_overlaps` compte les tableaux de pixels décodés distincts communs à chaque paire de partitions. Gardez ce rapport sur le site. Le profil écrit sur la sortie standard reste inchangé. Le décodage de toutes les images prend du temps. Des vues différentes, des recadrages ou une compression avec perte peuvent échapper à ce contrôle. [Méthode et limites](../plans/decisions-atelier.fr.md)

Si des copies ont pu être tournées ou retournées, utilisez `--compare-pixels /site/review/pixels.json --compare-orientations`. Le rapport local passe en version 2. `orientation_overlaps` regroupe l’original, les rotations par quarts de tour et les reflets. Pour un volume, la même transformation doit faire correspondre toutes les coupes dans leur ordre d’origine. Si les deux partitions contiennent une image et son reflet distinct, `pixel_overlaps` compte deux images et `orientation_overlaps` un seul groupe. Ne cumulez pas ces nombres. Ce contrôle parcourt les pixels huit fois.

Par exemple, deux images d’entraînement du patient `A` et une image de test du patient `A` donnent un pseudonyme commun. Une valeur vide ou absente laisse le cas sans comparaison. La comparaison respecte la casse et ignore les espaces en début et fin de texte. Deux pseudonymes différents pour une même personne peuvent masquer un chevauchement. Le contrôle porte sur les déclarations. L’indépendance des cohortes et la création des partitions relèvent du protocole d’étude. CLAIM demande de préciser à quel niveau les partitions sont disjointes. [CLAIM 2024, item 20](https://rsna.github.io/claim/item-20.html)

**Suspendre une évaluation automatisée pour vérification**

Avec un manifeste de validation ou de test, ajoutez `--fail-on-overlap` pour arrêter le traitement en cas de pseudonyme commun ou de correspondance détectée par les comparaisons d’images activées. Ajoutez `--require-pseudonyms` pour l’arrêter si un pseudonyme manque ou reste vide. Ces deux options sont indépendantes. Depuis `imaging/`, cette commande contrôle les pseudonymes et les copies exactes de fichiers.

```sh
uv run --locked python -m workshop_ml.input_profile /site/train/manifest.json --test-manifest /site/test/manifest.json --compare-files --fail-on-overlap --require-pseudonyms > input-profile.json
```

Lancez l’étape suivante uniquement si le code de sortie vaut `0`. Le code `3` indique qu’au moins une condition demandée a échoué. Le profil JSON et le rapport local de pixels éventuel sont conservés. La sortie d’erreur indique les partitions et les contrôles concernés. Tout autre code non nul signale une erreur. La réussite du contrôle ne garantit pas l’indépendance des patients.

**Comparer sur place les images de deux périodes**

Depuis `imaging/`, comparez deux cohortes sans pseudonyme commun. Renseignez `image` et `patient` pour chaque cas. Utilisez la même modalité et la même échelle d’intensité.

```sh
uv run --locked python -m workshop_ml.image_drift /site/reference/manifest.json /site/current/manifest.json
```

Le rapport JSON local donne le même poids à chaque patient. Il compare l’intensité et le contraste par canal avant la normalisation du modèle. `change` donne la moyenne actuelle moins celle de référence. `wasserstein` peut révéler un écart même lorsque les moyennes sont égales. Gardez le rapport sur le site. Évaluez séparément les performances du modèle. [Méthode et exemple chiffré](../plans/derive-imagerie.fr.md)

Pour automatiser la relecture, fixez `--min-patients` par cohorte, `--max-intensity-w1` ou `--max-contrast-w1` par canal. Chaque limite est facultative. Convenez des limites sur le site avant d’évaluer la période actuelle. La commande écrit le rapport et renvoie le code `3` si une limite n’est pas respectée. Les motifs figurent dans `review.outside_limits`. Le code `2` signale une erreur de données ou de commande. Le code `0` concerne les seuls contrôles demandés.

Ajoutez `--by-site-device` pour comparer chaque site et chaque appareil de ce site. Indiquez dans chaque cas deux alias stables, `site` et `device`, par exemple `nord` et `scope1`. Ces alias figurent dans le rapport local. Évitez les noms et les numéros de série. Un appareil à `null` indique le bilan du site. Les groupes absents d’une période ou de formats incompatibles restent visibles. Si vous avez fixé des limites, ces groupes déclenchent une relecture même si la moyenne du site reste stable.

Pour évaluer la segmentation binaire dans les mêmes groupes, ajoutez `--with-segmentation` à `--by-site-device`. Déclarez les mêmes empreintes `checkpoint_sha256` et `protocol_sha256` à la racine des deux manifestes. Chaque cas doit désigner deux fichiers, `mask` et `prediction`. La commande compare les empreintes déclarées. Elle suit le Dice des cas positifs, la fraction de positifs sans recouvrement et la fraction de négatifs avec fausse alerte. Fixez `--max-dice-drop`, `--max-no-overlap-rise` ou `--max-fp-rise` en valeur absolue entre 0 et 1. Une variation non calculable vaut `null` et demande une relecture si sa limite est active. `--min-patients` vérifie aussi chaque classe de référence séparément.

[Huit énigmes sur des images fictives](drift-lab.md). Deux caméras évoluent en sens opposé. Le score du site ne bouge pas. Saurez-vous repérer celle à vérifier ?

<a id="watch-retrieve-and-index-research-pdfs"></a>

## Suivre les publications, récupérer les PDF et les indexer

PDFium extrait d’abord le texte natif. Docling prend ensuite en charge les pages qui semblent numérisées ainsi que les tableaux cités dans les fiches d’étude. [Évaluation de l’extraction PDF](pdf-extraction.md)

Le service facultatif `literature-watch` alimente la bibliothèque partagée de PDF scientifiques dont la licence autorise la réutilisation. Par défaut, il s’exécute au démarrage puis une fois par jour. Définissez `LITERATURE_OBJECT_ACCESS_KEY` et `LITERATURE_OBJECT_SECRET_KEY` pour le service RustFS dédié. Avec une adresse de contact institutionnelle dans `UNPAYWALL_EMAIL`, le service peut aussi rechercher une copie à partir du DOI. Le portail vérifie que le lecteur est membre de l’espace avant de servir un PDF archivé.

Dans `.env`, `LITERATURE_SOURCES` sélectionne les sources publiques. La valeur par défaut est `arxiv,pubmed`. Pour activer les cinq services de recherche et le suivi des mises à jour par Crossref, définissez `LITERATURE_SOURCES=arxiv,pubmed,europepmc,doaj,openalex,crossref`.

Europe PMC recherche les articles de revues biomédicales. Le DOAJ retrouve les articles de revues en libre accès dont la politique d’évaluation est publiée. OpenAlex couvre plusieurs disciplines et accepte une clé facultative `OPENALEX_API_KEY`. Le portail distingue les articles de revue, les articles indexés dans le DOAJ et les publications signalées comme rétractées par OpenAlex. Pour confirmer l’évaluation par les pairs d’un article précis, vérifiez son type et les indications de la revue. [Europe PMC](https://europepmc.org/RestfulWebService) · [Critères du DOAJ](https://doaj.org/apply/guide/) · [OpenAlex](https://help.openalex.org/data/works/attributes/)

Avec arXiv activé, la veille revérifie les identifiants suivis même si les articles ne figurent plus dans les résultats par mots-clés. Une nouvelle version rejoint la file d’acquisition des PDF. Avec Crossref activé, la veille recherche les corrections et rétractations signalées pour les DOI suivis. La bibliothèque partagée télécharge un PDF lorsqu’une copie est disponible sous une licence acceptée. [Mises à jour Crossref](https://www.crossref.org/documentation/crossmark/)

```sh
docker compose --profile literature-watch up -d --build knowledge knowledge-rustfs literature-watch document-indexer
docker compose logs literature-watch document-indexer
```

| Agent | Entrée et sortie |
| --- | --- |
| Veille bibliographique | Inscrit dans la file les références arXiv, PubMed et DOI du catalogue à partir de leur identifiant. La recherche par sujet ajoute jusqu’à quatre publications récentes par source activée et par sujet public. Les sujets par défaut sont la segmentation, la classification et le comptage. |
| Acquisition | Vérifie la licence de la version arXiv ou retrouve le PMID dans PMC Open Data. Unpaywall peut signaler d’autres copies ouvertes à partir du DOI. L’agent télécharge le PDF en HTTPS, le stocke dans RustFS sous son empreinte SHA-256 et conserve l’URL source et le justificatif de licence. |
| Indexation | Relit le fichier stocké, vérifie son empreinte et extrait le texte dans un sous-processus soumis à des limites de ressources. PostgreSQL conserve les passages et leurs pages. Qdrant indexe leurs vecteurs dans la projection active du catalogue. Après reconstruction du catalogue, les documents déjà traités peuvent être réindexés. |
| Traitement des pages par Docling | Traite les pages laissées en attente par l’extraction native. Tesseract reconnaît le texte des pages numérisées. Pour vérifier une cellule, le lecteur de tableaux compare le numéro imprimé du tableau, la valeur, la ligne du modèle, l’en-tête de colonne et l’éventuel nom de cohorte à ceux de l’édition vérifiée. Une page en échec peut être reprise séparément. |

Ouvrez les mesures rapportées dans la fiche d’étude. Chaque valeur renvoie à une page physique, un numéro de tableau imprimé, une ligne et une colonne. La numérotation commence à un et inclut les en-têtes. Docling confirme une cellule seulement si l’empreinte SHA-256 de l’édition et les coordonnées concordent. Les cellules ambiguës gardent leur citation et sont signalées pour vérification humaine. Dans les résultats de recherche, les passages issus de l’OCR sont identifiés.

La veille ajoute aussi à la file les identifiants des publications déjà vérifiées afin d’en rechercher une copie sous licence. Si votre établissement possède une copie autorisée de l’édition vérifiée, utilisez la commande suivante pour contrôler ses tableaux. Seules les observations sur les métriques sont enregistrées dans PostgreSQL. Le PDF local reste en dehors de l’archive partagée.

```sh
docker compose --profile literature-watch run --rm -v "/site/papers:/papers:ro" document-indexer \
  python -m workshop_ml.pdf_enrichment --evidence-pdf /papers/article.pdf
```

L’image du service d’indexation contient les données OCR pour l’anglais, le français, le néerlandais et l’allemand. Dans `DOCLING_OCR_LANGUAGES`, précisez les codes souhaités parmi `eng,fra,nld,deu`, séparés par des virgules. Au cycle suivant, l’indexeur réexamine les pages natives et celles qui étaient sans texte. `kb.pdf_enrichment` conserve l’état de chaque page en attente et sa dernière erreur. `kb.metric_extraction` enregistre chaque vérification par empreinte du document et par coordonnées de cellule. [Définition des métriques vérifiées](../../imaging/evidence/study-cards.json)

Indiquez les sujets publics séparés par des virgules dans `LITERATURE_WATCH_TOPICS` et l’intervalle entre deux cycles en secondes dans `LITERATURE_WATCH_INTERVAL`. Le nombre de résultats récents est limité. Pour lancer un seul cycle, utilisez `docker compose --profile literature-watch run --rm literature-watch python -m workshop_ml.literature_watch --topic "polyp segmentation" --limit 4`. Avec `LITERATURE_LIVE=0`, les acquisitions sont suspendues. Les passages indexés restent consultables.

Pour indexer le catalogue public existant sans lancer de recherche par sujet, exécutez `docker compose --profile literature-watch run --rm literature-watch python -m workshop_ml.literature_watch --catalog-only --limit 4`. Chaque cycle tente jusqu’à quatre téléchargements et indexe jusqu’à quatre PDF admissibles. Les cycles suivants reprennent la file et réutilisent les PDF déjà stockés. Le service vérifie la licence de la version PMC la plus récente avant de la télécharger.

La bibliothèque partagée accepte automatiquement les copies sous licences CC0, CC BY et CC BY-SA. Le service vérifie que les destinations HTTPS et les redirections appartiennent aux hôtes scientifiques autorisés. Ajoutez au besoin votre dépôt institutionnel à `LITERATURE_PDF_HOSTS`. Si l’éditeur exige une connexion ou si le DOI ne peut être résolu, l’article reste en attente. L’acquisition reprend au premier cycle suivant un délai de sept jours pour une copie introuvable, ou d’une heure pour une panne transitoire. Chaque worker réserve une entrée à la fois. La file conserve les délais de reprise après redémarrage. [Licences arXiv](https://info.arxiv.org/help/license/index.html) · [Distribution et licences de PMC](https://pmc.ncbi.nlm.nih.gov/tools/pmcaws/) · [API Unpaywall](https://unpaywall.org/products/api)

Quand des passages de PDF répondent à la question, le catalogue peut en produire une synthèse. Chaque affirmation donne accès à l’extrait qui l’étaye et à la page correspondante du fichier archivé. La citation indique la version de l’éditeur lorsqu’elle est connue, ou l’empreinte SHA-256 du fichier. Si la génération est indisponible, le catalogue affiche les extraits retrouvés.

Le [plan de vérification des garde-fous documentaires](../plans/garde-fous-synthese.fr.md) décrit les décisions de publication, de repli vers les extraits et de consultation des sources externes.

Dans le catalogue, cherchez un sujet et ouvrez les passages de la bibliothèque de PDF. Chaque extrait donne la page et le lien vers le PDF archivé. Lisez le protocole de l’étude avant de créer une fiche modèle–étude. Les seuls mots-clés d’un article ne permettent pas d’établir la méthode d’annotation, les performances du modèle ou la présence d’une validation externe. Un document sans texte extractible reçoit le statut `no_text`. Sauvegardez ensemble le compartiment RustFS, PostgreSQL et Qdrant. Les requêtes suivantes permettent de suivre l’avancement dans PostgreSQL.

```sql
SELECT status, count(*) FROM kb.literature_watch GROUP BY status ORDER BY status;
SELECT pid, doi, license, sha256, indexed_at, last_error FROM kb.literature_watch ORDER BY seen_at DESC LIMIT 20;
```

<a id="workspace-knowledge-bases"></a>

## Bases de connaissances de l’espace de travail

Si la modification des paramètres est refusée, le panneau reste ouvert. Utilisez les liens du résumé pour atteindre les champs à corriger, puis enregistrez à nouveau. Les droits précédemment enregistrés continuent de s’appliquer pendant la correction.

Sous **Sources de recherche**, choisissez un format, puis **Filtrer les sources** pour parcourir les textes ou les éditions PDF courantes. Chaque page contient jusqu’à 20 sources, triées par titre puis par identifiant de document lorsque les titres sont identiques. Les liens de pagination conservent le format choisi. La consultation utilise les titres, les identifiants et les numéros de version des PDF. Les questions privées sont envoyées séparément par le formulaire de recherche. Le guide de conception GOV.UK recommande des liens vers les pages précédente et suivante pour parcourir une liste paginée. [GOV.UK Design System, Pagination](https://design-system.service.gov.uk/components/pagination/)

Connectez-vous au sous-domaine de votre hôpital ou de votre équipe et ouvrez **Catalogue scientifique → Bases de connaissances de l’espace**. Chaque membre peut créer une base **Personnelle** ou **Groupe**. Seul son créateur peut accéder à une base personnelle. Pour une base de groupe, le créateur choisit ses lecteurs parmi les membres actifs de l’espace. Seul le propriétaire actuel de l’espace peut créer et gérer une base **Tout l’espace**, que tous les membres peuvent consulter. Un utilisateur qui appartient à deux hôpitaux a des bases et des droits distincts dans chacun d’eux.

Vous pouvez aussi importer dans une base de l’espace un PDF doté d’une couche texte (24 Mio maximum). Son remplacement crée une nouvelle version. La recherche porte sur la version courante. Chaque phrase citée renvoie à sa page dans l’original chiffré. Une citation antérieure continue d’ouvrir sa version d’origine tant que le lecteur conserve ses droits.

À côté de la citation d’un PDF, ouvrez **Détails de la version** pour savoir si l’édition citée est actuelle ou remplacée. L’historique donne accès aux éditions disponibles de ce PDF dans la même base. Chaque édition conserve son lien vers la page citée et son empreinte SHA-256. L’historique utilise les métadonnées des documents et sa consultation ne charge aucun autre PDF. Ce choix adapte aux sources privées les recommandations du W3C sur l’identification des versions et leur historique. [Bonne pratique 7 du W3C](https://www.w3.org/TR/dwbp/#VersioningInfo) · [Bonne pratique 8 du W3C](https://www.w3.org/TR/dwbp/#VersionHistory)

Pour citer un extrait depuis la notice, copiez l’adresse du lien **Passage 2** avec le menu du navigateur. Le fragment repère cet extrait dans l’édition consultée. Pour un PDF, **Page 5 du PDF** ouvre la page physique enregistrée lors de l’extraction. La première page physique compte pour 1. Si cette métadonnée manque, la notice indique **Page du PDF indisponible** et garde le lien vers le passage extrait. L’ouverture du lien copié exige un accès à la base. [RFC 3986, § 3.5](https://www.rfc-editor.org/rfc/rfc3986#section-3.5) · [RFC 8118, § 3](https://www.rfc-editor.org/rfc/rfc8118#section-3)

Pour générer une synthèse dans une base de l’espace, renseignez `WORKSPACE_SYNTHESIS_URL` avec l’adresse du serveur Ollama de l’établissement et `WORKSPACE_SYNTHESIS_MODEL` avec le nom d’un modèle qui y est installé. Le portail utilise les passages accessibles au lecteur. Avec les paramètres par défaut ou si le modèle est indisponible, la réponse cite les phrases sélectionnées et donne la source de chacune.

Le même modèle relit chaque affirmation avec son seul passage et indique la langue de la réponse. Le portail retient les affirmations jugées étayées dans la langue demandée. Si aucune ne passe la relecture ou si le serveur échoue, il affiche les phrases originales avec leurs sources.

1. Nommez la base et fixez sa visibilité à la création. Dans une base de groupe, le créateur peut à tout moment ajouter ou retirer des lecteurs sous **Paramètres de la base de connaissances → Lecteurs du groupe**. Une fois la modification enregistrée, elle s’applique dès la prochaine ouverture de la base, consultation d’une source ou recherche.
2. Dans **Ajouter une source de recherche**, saisissez un titre sans identifiant personnel et un texte que vous avez le droit de partager. Une source accepte jusqu’à 16 000 caractères et 64 passages. L’enveloppe chiffrée lie le contenu immuable à l’établissement, à la base de connaissances et à l’UUID du document. Si le texte chiffré est déplacé vers une autre base, la vérification échoue. PostgreSQL conserve ce texte chiffré avec les métadonnées. Configurez d’abord les clés institutionnelles utilisées pour les objets médicaux. [Chiffrement et vérification de la signature](architecture.md#how-medical-records-are-encrypted-and-signed)
3. Posez une question privée dans la base ou sélectionnez cette base dans le catalogue scientifique. Le portail fusionne les classements par mots, par trigrammes de caractères et, si elle est activée, par similarité sémantique avec BGE-M3. Seul le serveur d’embedding local reçoit la question ou le titre et le passage à encoder. Qdrant stocke des vecteurs de 1 024 dimensions dont les coordonnées sont transformées avec la clé de la base. La réponse cite jusqu’à trois phrases issues de sources accessibles au lecteur.
4. Ouvrez une citation pour lire la source. À chaque consultation ou recherche, le portail vérifie que vous appartenez toujours à l’espace et que vous avez accès à la base. Retirer une source la rend immédiatement inaccessible par lecture, citation ou recherche par mots. Si Qdrant est indisponible, la recherche par mots reste disponible. Lancez `python manage.py sync_workspace_knowledge` dans le portail pour reprendre les écritures et suppressions de vecteurs en attente. Après restauration de la collection privée, ajoutez `--rebuild`. Une base vide peut être supprimée une fois tous les retraits traités.

Les lecteurs du groupe peuvent interroger la base et ouvrir les sources citées. Son créateur gère les lecteurs, ajoute ou retire les sources et peut révoquer un accès pendant une session. Chaque nouvelle requête vérifie les droits enregistrés, y compris l’ouverture d’un lien direct vers une citation. Pour modifier les lecteurs, ouvrez le sous-domaine de l’hôpital ou de l’équipe qui possède la base.

Pour activer la recherche sémantique privée, définissez séparément `WORKSPACE_EMBEDDING_URL` dans le portail. Utilisez l’adresse interne du serveur Ollama de l’établissement où `bge-m3:567m` est installé. Appliquez les migrations, puis lancez `python manage.py sync_workspace_knowledge` dans le portail pour indexer les sources existantes et reprendre les opérations en attente. Avec une adresse vide, la recherche par mots dans PostgreSQL et par trigrammes dans Qdrant reste active. En cas de panne de Qdrant, PostgreSQL peut encore fournir les résultats par mots.

Qdrant conserve des identifiants opaques de sources et de passages, le périmètre d’accès, les trigrammes sous forme de vecteurs creux protégés par clé et, si la fonction est activée, les vecteurs denses BGE-M3 transformés séparément pour chaque base. Protégez ces index comme des données dérivées confidentielles. Une restauration nécessite des sauvegardes cohérentes de PostgreSQL, du registre de clés et des vecteurs. [Extraction étendue](../../website/workspace_search.py) · [Essais d'isolement et de récupération à trois hôpitaux](../../website/test_workspace_knowledge.py)

Dans la liste des sources, **Retirer la source** ouvre une page de confirmation qui affiche la base et le titre. Le retrait concerne la source texte sélectionnée ou toutes les éditions de la série PDF dans cette base. Les liens vers les notices, les passages et les PDF concernés cessent alors de fonctionner. Choisissez **Annuler** pour retrouver la même page et le même filtre de format ou **Confirmer le retrait** pour continuer. Le portail vérifie de nouveau le droit de gestion au moment de la confirmation. Cette étape applique la recommandation du W3C pour la suppression d’enregistrements. [WCAG 2.2, critère 3.3.4](https://www.w3.org/WAI/WCAG22/Understanding/error-prevention-legal-financial-data.html)

<a id="how-retrieval-works"></a>

## Comment le catalogue retrouve les publications

Le diagramme montre comment les bases locales, les deux agents de recherche publique et le générateur privé facultatif contribuent à la réponse. [Parcours d’une recherche scientifique](architecture.md#scientific-search-and-evidence)

1. Le catalogue retrouve directement un modèle recherché par nom d’architecture. Pour une recherche thématique, PostgreSQL classe les titres et résumés par recherche en texte intégral. Qdrant interroge le même corpus par similarité cosinus. L’indexation sémantique latente calcule localement une base de 64 dimensions, ou moins pour un petit corpus, sans identifiants d’accès externes.
2. Si le vocabulaire est installé, le moteur rapproche les expressions normalisées, les synonymes et les codes des concepts OMOP. Une requête Cypher paramétrée dans Neo4j peut suivre une mention directe, un descendant immédiat de SNOMED CT ou une relation active `Maps to`, puis la publication citée pour le modèle. La réponse donne les codes source et cible, la relation, la publication et la version du vocabulaire. Une mention atteste la présence d’un terme dans un texte. Vérifiez le contexte pour en interpréter la portée.
3. La fusion des rangs réciproques combine les classements lexical, vectoriel et par graphe. Pour une question sur une entité précise, le graphe fournit un chemin que le lecteur peut vérifier. Une synthèse des communautés du graphe répondrait à une autre question, par exemple celle des thèmes de l’ensemble du corpus. Le benchmark actuel évalue la recherche pour des questions individuelles. [Modes de requête de Microsoft GraphRAG](https://microsoft.github.io/graphrag/query/overview/) · [Recherche hybride dans Qdrant](https://qdrant.tech/documentation/search/hybrid-queries/)
4. Un agent LangChain interroge chaque service de recherche activé en complément du catalogue. En l’absence de résultat, chaque agent peut élargir sa recherche une fois. arXiv cherche dans les résumés et PubMed dans les titres et résumés. Chaque agent dispose de 16 secondes au total. L’agent chargé des preuves vérifie que les fiches enregistrées correspondent aux versions approuvées. Si la recherche thématique ne trouve aucun résultat vérifié, le catalogue cherche aussi par étude et privilégie les fiches vérifiées. Les publications découvertes en ligne sont regroupées par fournisseur avec leur lien canonique.

Quand une recherche en ligne renvoie le même identifiant de publication qu’une citation du catalogue, l’agent le signale. Cela renseigne sur la façon dont l’article a été trouvé. Pour juger de la validation, consultez la population et les résultats documentés dans la fiche d’étude. Un article nouvellement trouvé doit d’abord être relié à un modèle vérifié avant d’étayer une recommandation.

### Routage automatique des recommandations

`/recommend` utilise le RAG par défaut et indique l’agent choisi dans `route`. Une question comme *Quels modèles pour segmenter des polypes en coloscopie avec une validation externe et un score de Dice ?* active le KAG. Il recherche le sujet dans le catalogue et l’ontologie, puis vérifie que la même fiche d’étude documente chaque critère pour ce modèle. Une métrique nommée exige une cellule de tableau citée. La réponse conserve les limites de validation décrites par l’étude et donne accès à la bibliographie quand les preuves manquent.

Lorsque `OLLAMA_URL` est défini, la synthèse RAG et le CAG utilisent par défaut `medgemma2:26b`. Le service `knowledge` précharge le modèle en arrière-plan au démarrage et le garde en mémoire entre les requêtes. `OLLAMA_PRELOAD=0` reporte le chargement à la première demande. Dans l’atelier Docker Compose, installez le modèle avec `docker compose exec ollama ollama pull medgemma2:26b`. Pour un hôpital autonome, utilisez la commande `inference install` de l’installateur avec le dossier de l’hôpital. `OLLAMA_MODEL` permet de choisir un autre modèle installé. [Installation et vérification d’Ollama](hospital-installation.md#local-inference)

Une question comme *Comparer Dice et IoU* peut utiliser le CAG. Son guide public couvre Dice, l’IoU, la précision et le rappel dans les quatre langues du portail. Ollama reçoit le guide versionné comme préfixe réutilisable ainsi que les noms normalisés des métriques. Le portail affiche les passages cités. `guide.cached_tokens` indique combien de jetons Ollama déclare avoir réutilisés, ou `null` si le moteur ne fournit pas cette mesure. En cas d’indisponibilité ou de sélection invalide, le service revient au RAG et précise le motif dans `cag_status`. La recherche simple, les comparaisons en aveugle et les bases privées suivent leurs circuits habituels. [Passages du guide](../../imaging/evidence/method-guide.json) · [API de génération Ollama](https://docs.ollama.com/api/generate)

Sur un serveur CPU à mémoire limitée, `OLLAMA_CPU_REPACK=0` peut réduire le coût du démarrage. Le modèle 26B accède aux poids par projection mémoire et génère un jeton pour vérifier sa disponibilité. Le portail envoie `Prefer: respond-async`. Avec le préchargement activé, chaque requête attend au plus une seconde le classement. La bibliographie reste visible et les consultations suivantes retrouvent le même calcul sur les preuves publiques. Le classement du catalogue en arrière-plan est plafonné à 90 secondes. Les clients synchrones de l’API gardent un délai de classement de 40 secondes. Si Ollama redémarre pendant cette vérification, le portail continue à interroger le service après les deux premiers échecs. Chaque nouvelle tentative est espacée de trois secondes. Un troisième échec consécutif renvoie `unavailable`.

Une question générale comme *ulcères en coloscopie* emprunte le RAG. Si la cible ne correspond à aucune population vérifiée, le modèle reçoit une liste abrégée de populations étudiées ou de titres de publications publiques. Les références intégrales restent consultables. `no_selection` indique que le modèle n’a retenu aucun choix étayé. `advice.status=insufficient_evidence` indique que les fiches d’étude ne permettent pas d’établir l’adéquation à la cible demandée.

Le délai s’applique à chaque requête du catalogue. Avec `warming`, la bibliographie disponible s’affiche immédiatement. Si JavaScript est activé, le navigateur consulte `/modeles/synthese/` avec un jeton signé lié à l’utilisateur et à son établissement. Si les résultats publics correspondent déjà à ce que vous lisez, le portail confirme qu’ils sont à jour. Lorsque la nouvelle réponse publique est prête, choisissez **Afficher les résultats actualisés** pour la lire. Les fiches ouvertes restent en place jusqu’à cette action. Les résultats privés restent affichés. Sans JavaScript ou après l’expiration du jeton au bout de 300 secondes, relancez la recherche pour obtenir les derniers résultats. Le temps entre le clic et la synthèse comprend le chargement du modèle. La [procédure d’exploitation à l’hôpital](hospital-installation.md#local-inference) décrit l’installation, le diagnostic et le test à froid.

Un appel synchrone à `POST /recommend` peut renvoyer la synthèse dès la première réponse lorsque la recherche retrouve des passages de PDF, même si le modèle démarre à froid. Après la recherche, le service dispose de 240 secondes au total pour charger le modèle, rédiger la réponse et vérifier chaque affirmation dans le passage cité.

<a id="verify-a-running-search"></a>

## Vérifier une recherche sur une instance active

Connectez-vous au sous-domaine de l’hôpital et ouvrez le **Catalogue scientifique**. Choisissez **Segmentation** et saisissez `polyp segmentation` dans les mots-clés de recherche publique. Pour examiner la réponse de l’API dans l’atelier Compose, ouvrez un interpréteur Python avec `docker compose -p aimer -f compose.knowledge.yaml exec knowledge python`, puis exécutez cet exemple.

```python
import httpx

query = {
    "q": "Which models could segment colorectal polyps on colonoscopy images?",
    "goal": "segmentation", "format": "2d", "annotations": "masks", "audience": "researcher",
    "lang": "en", "public_query": "polyp segmentation colonoscopy",
}
response = httpx.post("http://127.0.0.1:8010/recommend", json=query, timeout=httpx.Timeout(300, connect=5))
response.raise_for_status()
answer = response.json()
print({key: answer[key] for key in ("catalog_status", "vector_status", "graph_status", "generation_status")})
print([(source["source"], source["status"], len(source["publications"])) for source in answer["literature"]])
print(answer["advice"]["status"], [entry["model"] for entry in answer["advice"]["candidates"]])
```

| Champ de réponse | Interprétation |
| --- | --- |
| `advice` | `candidates`, `provisional`, `needs_annotations` ou `insufficient_evidence`, plus la question de suivi et les études citées. |
| `catalog_status` | `ok` indique que PostgreSQL a répondu. La recherche peut avoir abouti sans trouver de modèle. |
| `vector_status` | `ready` indique que la recherche vectorielle dense s’est terminée. Une recherche directe par nom de modèle renvoie normalement `not_requested`. En cas de panne de Qdrant, les résultats PostgreSQL et les chemins d’ontologie disponibles restent consultables. |
| `graph_status` | `ready` indique une traversée d'ontologie publiée. `no_match` signifie que le vocabulaire ne contient aucun terme actif correspondant. `pending`, `no_vocabulary` et `unavailable` identifient des conditions opérationnelles distinctes. |
| `literature` | Chaque fournisseur consulté déclare `ok`, `busy`, `unavailable` ou `local_only`. Une recherche lancée depuis une base privée utilise `literature_scope=local` et renvoie une liste vide. Une recherche publique peut utiliser le thème par défaut de l’objectif. La liste est vide si la recherche en direct est désactivée ou si aucun fournisseur n’est interrogé. |
| `generation_status` | `warming` indique le démarrage du modèle ou un classement en cours. Pour le RAG, `applied` indique qu’au moins un candidat sélectionné cite une référence qui lui avait été fournie. Pour le CAG, le serveur a vérifié les identifiants des passages du guide et la couverture des notions demandées. `no_selection` conserve la bibliographie après une sélection vide. `disabled` signale une génération désactivée et `unavailable` un échec. `not_requested` s’applique au KAG et aux demandes sans candidat à classer. |

Les comparaisons en aveugle et les benchmarks exigent que toutes les méthodes prévues soient disponibles. Si Qdrant tombe en panne pendant une recherche thématique, le service suspend la comparaison pour ne pas attribuer un résultat partiel à la méthode complète. Pour la télémétrie, consultez séparément la trace dans votre projet Langfuse. [Configuration des traces](observabilite.md#langfuse-traces)

### Exporter les références affichées

Sous une source publique, **Télécharger ces références (CSL-JSON)** enregistre les notices affichées pour cette source. Le fichier est importable dans un gestionnaire bibliographique comme Zotero. Il conserve la précision des dates, les DOI fournis, les identifiants PubMed et les rétractations signalées. Les auteurs et les dates manquants sont omis. Le fichier provient de la réponse déjà affichée, même avec JavaScript désactivé. [CSL-JSON](https://github.com/citation-style-language/schema/blob/master/schemas/input/csl-data.json) · [Zotero](https://www.zotero.org/support/kb/importing_standardized_formats)

arXiv distingue le premier dépôt de la date de la révision consultée. Lorsque la source identifie une version, le portail et le fichier exporté renvoient à cette version. L’export utilise la date du premier dépôt. Pour une ancienne réponse dont la date est ambiguë, il omet cette date. [arXiv API, § 3.3.2.1](https://info.arxiv.org/help/api/user-manual.html#3321-title-id-published-and-updated)

<a id="input-and-output-safeguards"></a>

## Contrôle des requêtes et des réponses

Le portail envoie une requête POST protégée par CSRF. Avant d’appeler un outil ou de démarrer une trace, le service Knowledge valide les champs, les types, les longueurs, le texte normalisé et les valeurs autorisées. Il rejette les clés dupliquées, les requêtes trop volumineuses et les identifiants reconnaissables, notamment les adresses électroniques. Saisissez uniquement des descripteurs de recherche. Le filtrage par motifs ne garantit pas l’anonymisation d’un texte clinique libre.

Seules les phrases composées entièrement de termes scientifiques approuvés peuvent atteindre les services publics de littérature. Une phrase contenant un terme inconnu reste dans la récupération locale. Les noms de modèles et les valeurs locales `q` restent locaux. Une recommandation sans mots clés publics peut utiliser un sujet public prédéfini pour sa tâche. Régler `LITERATURE_LIVE=0` pour une opération hors ligne. En RAG, le générateur local sélectionne des identifiants de modèles et de publications parmi les preuves retrouvées. En CAG, il sélectionne des identifiants de passages du guide public. Le serveur fournit les conseils affichés et résout les liens. Langfuse enregistre les périodes, les dénombrements, l'état de la source et les identifiants publics.

<a id="study-evidence"></a>

## Vérifier les résultats d’une étude

Sous une publication, dépliez la fiche d’étude pour consulter les annotations, la population, les mesures rapportées et la validation externe du modèle concerné. Chaque résultat renvoie à un court extrait, à la version de la publication et à la page du PDF. Elle distingue les jeux de données au sein d’un même article et les modèles évalués sur un même jeu. Les relations non vérifiées et les champs non documentés sont signalés. Pour interpréter un résultat sur un jeu de test indépendant de l’entraînement, vérifiez la portée que lui donne la source.

Dans le catalogue scientifique, dépliez la fiche revue et utilisez son lien de téléchargement. Le fichier JSON UTF-8 conserve le texte anglais du registre, le statut des champs manquants, les passages cités et leurs pages. Les valeurs gardent la précision du tableau publié. L’empreinte SHA-256 dans l’adresse du téléchargement identifie le fichier exporté. La valeur `pdf_sha256` à l’intérieur identifie le PDF source. Conservez le fichier avec votre protocole pour pouvoir retrouver la citation après une mise à jour du catalogue.

Pour les quatre fiches de segmentation en coloscopie, le champ population reprend le sujet explicite du jeu de données. Le tableau 1 de Zhou et al. relie la ligne des polypes du côlon à ASU–Mayo. Fan et al. classent CVC-ColonDB parmi les jeux de segmentation de polypes, puis précisent le nombre de séquences. Le classement peut ainsi retrouver les polypes dans ces cohortes, tout en laissant le nombre de patients non documenté. Les scores restent associés au modèle, à la mesure et au tableau d’origine. [Zhou et al., p. 5 et 7](https://arxiv.org/pdf/1807.10165v1#page=5) · [Fan et al., p. 5 à 7](https://arxiv.org/pdf/2006.11392v4#page=5)

Pour documenter une autre étude, ajoutez dans `imaging/evidence/study-cards.json` la version de la publication, les références de pages, de courts extraits, l’identifiant exact du modèle dans le catalogue, l’identifiant d’étude et les quatre champs de la fiche. Utilisez `null` quand les passages examinés ne renseignent pas un champ. Reconstruisez le catalogue avec `python -m workshop_ml.catalog` dans l’environnement de `knowledge`. PostgreSQL relie chaque fiche à son modèle et à sa publication et la prend en compte dans l’empreinte du catalogue. Par exemple, les fiches CVC-ColonDB distinguent les lignes du tableau correspondant à U-Net et à U-Net++. [PraNet, tableau 2](https://arxiv.org/pdf/2006.11392v4#page=7)

<a id="three-hospital-blinded-evaluation"></a>

## Comparer les recommandations en aveugle dans trois hôpitaux

Dans l’administration centrale de Django, ouvrez les évaluations en aveugle, ajoutez une évaluation, saisissez les mots-clés et la tâche, puis sélectionnez trois hôpitaux distincts. Un même instantané PostgreSQL fixe jusqu’à trois candidats par méthode. Une liste combine recherche lexicale et vectorielle, l’autre ajoute le graphe et l’examen des fiches d’étude. Le panel conserve l’édition des sources et les deux listes. La comparaison exclut les découvertes en ligne et le classement par le générateur.

Sur le sous-domaine de leur hôpital, les membres ouvrent les évaluations en aveugle dans le **Catalogue scientifique**. Chaque hôpital voit les listes A et B dans un ordre aléatoire qui reste fixe. Les deux ordres possibles sont représentés parmi les trois hôpitaux. Les évaluateurs voient les modèles, les études et les extraits. Ils notent de 1 à 5 la pertinence et la solidité des sources. Chaque hôpital et chaque évaluateur votent au plus une fois par panel. Après le troisième vote, les établissements participants découvrent les méthodes et leurs moyennes. Ces notes reflètent l’avis des évaluateurs sur les recommandations.

Filtrez les invitations de votre hôpital par statut et par objectif. **Ouvert à l’évaluation** regroupe les dossiers qui attendent votre vote. Après son enregistrement, **En attente des autres hôpitaux** indique que le vote se poursuit. Lorsque le statut indique **Résultats disponibles**, ouvrez la question pour consulter les moyennes, l’objectif, la date d’ouverture de l’évaluation et l’édition des sources figée à cette date. Ces trois statuts permettent de repérer l’action à entreprendre dès la liste des invitations. [Harley, Visibility of System Status, Nielsen Norman Group, 2018](https://www.nngroup.com/articles/visibility-system-status/)

Après le troisième vote, choisissez **Télécharger les moyennes (CSV)**. Le fichier `aimer-evaluation-<UUID>.csv` contient une ligne par méthode. `panel_id` identifie l’évaluation, `method` vaut `hybrid` ou `multiagent` et `hospitals` indique le nombre de bulletins soumis (3). `mean_relevance` et `mean_evidence` donnent les moyennes des notes de pertinence et d’appui par les sources sur une échelle de 1 à 5, arrondies à deux décimales. Chaque établissement reçoit les mêmes données en UTF-8, avec une virgule entre colonnes et un point décimal. La question en texte libre, les identités et les notes individuelles restent dans le portail pour limiter le transfert aux résultats agrégés. L’en-tête et les lignes suivent le format CSV documenté. [RFC 4180, § 2](https://www.rfc-editor.org/rfc/rfc4180#section-2)

Pour retrouver l’évaluation à partir du fichier, copiez la valeur de `panel_id` dans **Identifiant de l’évaluation (UUID)** sur la liste des invitations, puis appliquez les filtres. Un hôpital invité retrouve le lien vers son propre bulletin. L’identifiant se combine avec le statut et l’objectif. Les trois établissements utilisent le même UUID pour cette évaluation. [RFC 9562](https://www.rfc-editor.org/rfc/rfc9562)

<a id="import-a-licensed-athena-dump"></a>

## Importer un export Athena sous licence

Utilisez un export institutionnel Athena contenant SNOMED CT. Un administrateur habilité dépose le ZIP dans un stockage privé. L’importateur accepte l’archive d’origine ou un répertoire de fichiers TSV extraits. Il lit en flux cinq tables de vocabulaire OMOP CDM 5.4 (`VOCABULARY`, `CONCEPT`, `CONCEPT_SYNONYM`, `CONCEPT_RELATIONSHIP` et `CONCEPT_ANCESTOR`). Il vérifie les en-têtes et la présence d’une version datée et active de SNOMED, enregistre la version et les empreintes SHA-256, puis reconstruit les mentions des articles publics dans une transaction PostgreSQL. En cas d’erreur, la version précédente reste en place. Les autres tables de l’export ne sont pas importées. Les identifiants de langue restent dans `omop.concept_synonym`. La couverture linguistique dépend de l’export. [OHDSI CDM 5.4](https://ohdsi.github.io/CommonDataModel/cdm54.html) · [Athena](https://athena.ohdsi.org/) · [Licences SNOMED](https://www.snomed.org/get-snomed)

Configurez des secrets distincts pour `KNOWLEDGE_DB_PASSWORD`, `KNOWLEDGE_APP_PASSWORD`, `QDRANT_API_KEY` et `NEO4J_PASSWORD` dans l’environnement de déploiement. Vous pouvez démarrer les services du catalogue indépendamment du portail. Reprenez le même nom de projet Compose pour démarrer ensuite l’atelier complet.

```sh
docker compose -p aimer -f compose.knowledge.yaml up -d --build knowledge-graph-index
```

L’API Knowledge, l’indexeur du graphe, PostgreSQL, Qdrant et Neo4j utilisent la politique de redémarrage `unless-stopped`. Après un redémarrage de Docker, vérifiez leur état avec `docker compose -p aimer -f compose.knowledge.yaml ps`. Répétez ensuite la [vérification sur une instance active](#verify-a-running-search) pour contrôler le catalogue et l’ontologie publiés.

Pour importer une seule archive, faites pointer `ATHENA_EXPORT_DIR` vers un dossier existant, par exemple `D:/OMOP` sous Windows. L’importateur le monte en lecture seule. Il attend un fichier ZIP stable dont le répertoire central est lisible, le vérifie au fil de sa lecture, puis s’arrête après l’importation. Laissez uniquement le ZIP attendu dans ce dossier. Pour une édition ultérieure, reprenez la même commande avec `--force-recreate athena-import`.

```sh
docker compose -p aimer -f compose.knowledge.yaml --profile vocabulary up -d athena-import
docker compose -p aimer -f compose.knowledge.yaml logs -f athena-import
```

Pour sélectionner un fichier explicite ou un répertoire extrait dans le montage, exécutez l'importateur directement.

```sh
docker compose -p aimer -f compose.knowledge.yaml run --rm athena-import python -m workshop_ml.terminology /athena/vocabulary.zip
docker compose -p aimer -f compose.knowledge.yaml exec knowledge-postgres psql -U aimer_knowledge -c 'SELECT version, imported_at, fingerprint FROM kb.vocabulary_release'
```

Conservez les archives et les sauvegardes des bases dans le stockage couvert par la licence. Dimensionnez le volume PostgreSQL pour les tables décompressées, les index, le journal WAL et les fichiers temporaires. Les ports des conteneurs sont internes. Entre hôtes, utilisez un réseau protégé et des connexions chiffrées. Pour reconstruire le catalogue, lancez `python -m workshop_ml.catalog` dans le conteneur `knowledge`. Le service bascule sur la nouvelle collection Qdrant une fois les vecteurs transférés et les métadonnées validées. La collection précédente reste disponible pour les requêtes déjà en cours. Sauvegardez PostgreSQL et Qdrant ensemble. Avant de supprimer une ancienne collection ou une construction interrompue parmi `aimer_papers_*`, confirmez le nom actif dans `kb.catalog`, attendez la fin des lectures et vérifiez une sauvegarde.

<a id="neo4j-projection-and-recovery"></a>

## Publier et restaurer le graphe Neo4j

Une fois par minute, `knowledge-graph-index` compare les empreintes du catalogue et du vocabulaire. Il publie la partie du graphe nécessaire aux articles du corpus. Les nœuds de modèle, d’article et de concept portent un identifiant d’édition. Les relations `CITES` et `MENTIONS` relient les sources. `HAS_CHILD` et `MAPS_TO` permettent de suivre une relation supplémentaire. Les dates de validité et le statut des concepts sont contrôlés au moment de la requête. PostgreSQL fournit les noms, les champs de citation et les informations de version.

```mermaid
flowchart LR
    Model["Modèle"] -->|CITES| Paper["Article"]
    Paper -->|MENTIONS| Concept["Concept"]
    Parent["Parent"] -->|HAS_CHILD| Concept
    Source["Source"] -->|MAPS_TO| Concept
```

Le service écrit la nouvelle édition dans Neo4j, vérifie chaque lot, puis publie son identifiant dans `kb.graph_release`. Une interruption laisse l’édition publiée précédente intacte. La recherche n’utilise une édition que si les deux empreintes concordent. Si le graphe est en attente ou indisponible, l’API l’indique dans `graph_status` et continue avec PostgreSQL et Qdrant. Une recherche directe de modèle peut se passer du graphe. Pour lancer la synchronisation immédiatement, exécutez `docker compose exec knowledge python -m workshop_ml.graph`. Réservez l’accès au volume Neo4j. Une projection perdue peut être reconstruite à partir du catalogue et du vocabulaire restaurés dans PostgreSQL. Avant de retirer une ancienne édition, attendez la fin des lectures et vérifiez `kb.graph_release`. [API de requête Neo4j](https://neo4j.com/docs/query-api/current/query/)

<a id="compare-retrieval-over-time"></a>

## Comparer les résultats de recherche dans le temps

À chaque commit testé, la CI d’imagerie publie `benchmark-recherche/run.json`. On y trouve le rappel à cinq résultats, le rang réciproque, les identifiants et la latence par requête, l’empreinte du corpus et la version du vocabulaire. L’essai utilise cinq jugements de pertinence bibliographique publics et trois cas terminologiques synthétiques (synonyme, hiérarchie et correspondance entre vocabulaires). Pour une évaluation en recherche clinique, utilisez des jugements de pertinence établis indépendamment et approuvés dans votre établissement. Depuis `imaging/`, lancez le benchmark avec vos propres cas JSON sur le catalogue installé.

```sh
uv run --locked --extra rag python -m benchmarks.retrieval --cases benchmarks/retrieval_reference.json
```
L’artefact `benchmark-knowledge-routing` couvre 12 scénarios en anglais, français, néerlandais et allemand, répétés trois fois chacun. Il vérifie la bibliographie et l’abstention du RAG par défaut, les candidats reliés aux études par le KAG et les passages du glossaire cités par le CAG. Un deuxième rapport vérifie que quatre requêtes simultanées conservent la bibliographie et ne déclenchent qu’une inférence de classement. PostgreSQL, Qdrant et Neo4j utilisent des données de test isolées. Les réponses HTTP d’Ollama sont contrôlées pour rendre le test reproductible. Les temps de chargement et de génération du modèle se mesurent sur le matériel déployé.

<a id="updating-the-timm-bibliography"></a>

## Mise à jour de la bibliographie timm

Lorsqu’une pull request met à jour timm, exécutez les commandes suivantes depuis `imaging/`. Publiez les références actualisées, la version de la dépendance et le fichier de verrouillage sur la même branche. Le script consulte la documentation de la version concernée, retrouve les nouveaux articles cités sur arXiv et conserve les DOI vérifiés auprès des éditeurs, notamment pour TinyNeXt. La CI construit ensuite le catalogue hors ligne et vérifie la présence d’une citation pour chaque modèle installé.

```sh
uv sync --locked --extra rag --python 3.15.2
uv run --locked --extra rag python tools/refresh_literature.py --catalog-only
```
