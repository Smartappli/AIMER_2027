<a id="literature-search-and-experiment-tracking"></a>

# Recherche documentaire et suivi des expériences

[English](../observabilite.md) · **Français** · [Nederlands](../nl/observabilite.md) · [Deutsch](../de/observabilite.md)

<a id="corpus-and-retrieval"></a>

## Corpus et recherche documentaire

Le service `knowledge` rassemble les notices de timm et de SMP ainsi que les résumés scientifiques du répertoire `imaging/evidence/`. PostgreSQL indexe les documents et Qdrant leurs représentations vectorielles. Dans la documentation de chaque version de timm, les tableaux associent les architectures et les publications aux familles de modèles. Chaque référence précise si elle décrit une architecture, une famille, une variante des poids ou une méthode d’évaluation. Un seul article peut donc concerner plusieurs modèles. [Documentation de timm](https://huggingface.co/docs/timm/)

Le connecteur arXiv de LangChain retrouve les notices par identifiant. Le connecteur PubMed interroge Entrez EFetch pour les PMID déjà examinés. Le fichier `imaging/tools/refresh_literature.py` recense les identifiants autorisés et les conditions de réutilisation. Pour l’évaluation de la segmentation, le corpus comprend *The Medical Segmentation Decathlon*, de Michela Antonelli et ses collègues. Le fichier `articles.json` conserve les auteurs et la licence de l’article. arXiv diffuse ses métadonnées descriptives sous CC0. [Article et licence](https://pmc.ncbi.nlm.nih.gov/articles/pmid/35840566/) · [Conditions d’utilisation de l’API arXiv](https://info.arxiv.org/help/api/tou.html)

Pour actualiser le corpus, exécutez ces commandes depuis `imaging/` avec un accès au réseau.

```sh
uv run --locked --extra rag python tools/refresh_literature.py
uv run --locked --extra rag python -m workshop_ml.catalog
```

Le catalogue local reste consultable hors ligne. Si la recherche en ligne est activée, les agents interrogent en parallèle le catalogue, arXiv et PubMed. L’agent chargé des preuves rapproche les identifiants des publications de ceux des citations du catalogue et compare les fiches d’étude enregistrées à leurs versions approuvées. Un article trouvé lors d’une recherche en ligne apparaît dans la réponse de l’utilisateur. La veille s’appuie sur ses propres thèmes pour alimenter la collection. La recherche dans les PDF consulte les articles de cette collection déjà indexés. Les résultats d’un nouvel article restent à examiner. Renseignez `OLLAMA_URL` pour activer le classement local avec `medgemma2:26b`, le modèle par défaut. La variable facultative `OLLAMA_MODEL` permet de choisir un autre modèle installé. En RAG, `applied` indique qu’au moins un candidat sélectionné cite une référence fournie au générateur pour ce candidat. La pertinence de la population s’apprécie à la lecture de la fiche. En CAG, `applied` confirme que les identifiants renvoient à des passages valides du guide couvrant les notions demandées. Les performances cliniques doivent être évaluées séparément dans la population visée. [Vérifier une recherche et le vocabulaire OMOP](knowledge.md#verify-a-running-search)

<a id="langfuse-traces"></a>

## Traces Langfuse

Renseignez `LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY` et `LANGFUSE_SECRET_KEY` pour le service `knowledge`, puis recréez-le. Lancez une recherche dans le **Catalogue scientifique**. Dans Langfuse, ouvrez la trace `literature-rag` pour une recommandation ou `literature-search` pour une recherche simple. Vous y trouverez la durée de chaque étape, les sources disponibles, le nombre de correspondances et les identifiants publics des citations. Pour une recommandation, la trace précise aussi si le générateur privé est intervenu. Le texte de la requête, les instructions envoyées au modèle, le texte généré et les images restent hors des traces. [Observations dans Langfuse](https://langfuse.com/docs/observability/overview)

Une question de méthode traitée par le CAG produit une trace `cag-agent` avec `route=cag` et `generation_status=applied`. En cas d’échec, la trace `literature-rag` contient `cag_status`. L’appel CAG et les lectures optionnelles du graphe et des vecteurs partagent le même délai, y compris la recherche d’encodeurs et de passages PDF. Les métadonnées exportées se limitent aux statuts et compteurs prévus. Les prompts, le texte du guide et le contenu des KB privées en sont exclus.

<a id="mlflow-experiments"></a>

## Expériences MLflow

Dans l’atelier Docker Compose, renseignez `MLFLOW_TRACKING_URI=http://mlflow:5000` dans `.env`, puis démarrez le profil de suivi.

```sh
docker compose --profile tracking up -d --build mlflow portal alpha-worker beta-worker gamma-worker
```

Ouvrez l’interface de suivi. Chaque expérience `aimer/tenant-<id>` regroupe les tentatives que MLflow a pu enregistrer pour cet espace. Si le suivi échoue avant la création de l’exécution, MLflow n’en garde aucune trace. Si l’envoi des paramètres initiaux échoue après la création, le nœud tente de marquer l’exécution `FAILED`, puis poursuit la tâche sans suivi. Le processus de calcul reçoit l’identifiant de l’espace auquel appartient la tâche, même lorsqu’un hôpital traite une image déposée par son équipe. Quand les écritures aboutissent, le suivi consigne la tâche, la version de PyTorch, la durée et l’état final. Une panne ultérieure peut laisser manquer des métriques, des relevés de ressources, la durée ou l’état final. Le nœud journalise les échecs de suivi sans interrompre le calcul. Pour la segmentation, le suivi inclut l’encodeur, le décodeur, le nombre d’époques et la perte d’entraînement. Flower enregistre la perte d’évaluation locale à chaque tour. Le comptage consigne les nombres d’images et de plans traités. [Interface locale MLflow](http://localhost:5000)

L’interface MLflow locale s’adresse aux opérateurs. Avant d’ouvrir un accès direct aux utilisateurs hospitaliers, configurez l’authentification et les autorisations de MLflow ou déployez un serveur privé par établissement. Le volume `mlflow-data` conserve les métadonnées de suivi. Les images, les points de contrôle et les résultats individuels demeurent dans les espaces de stockage prévus. [Suivi des expériences dans MLflow](https://mlflow.org/docs/latest/ml/tracking/)

Définissez `MLFLOW_TRACKING_URI` dans le processus du benchmark pour consigner le protocole synthétique public dans `aimer/benchmark/comptage`. Il enregistre le commit, les empreintes du protocole, la précision, le rappel, l’erreur absolue moyenne et la latence. Pour un manifeste privé, sélectionnez explicitement l’expérience de destination avec `MLFLOW_BENCHMARK_EXPERIMENT`.

La simulation à trois hôpitaux consigne chaque exécution réussie dans `aimer/benchmark/poisoning`. Comparez `subtle.detection.rate`, `coordinated.detection.rate` et `rounds.false_positive.rate` en tenant compte des valeurs `.total`, `.low95` et `.high95` associées. Le paramètre `series` identifie la cohorte et la politique. `step_N_commit` indique le commit de chaque mesure historique. Si MLflow ne peut pas enregistrer les résultats, le benchmark échoue. [Reproduire la simulation et consulter les résultats](benchmark.md#three-hospital-poisoning-detection)

<a id="worker-resources-and-network-traffic"></a>

## Ressources des processus de calcul et trafic réseau

Dans l’atelier d’imagerie du propriétaire, la dernière mesure figure à côté de chaque tâche. Le processus de calcul transmet ses mesures avec les rapports de progression, les signaux périodiques et le bilan final, en utilisant le bail en cours. Si le suivi est actif, le processus tente d’envoyer ces mesures à MLflow toutes les 30 secondes et à la fin de chaque tentative, même si le calcul échoue. Le numéro d’étape correspond au temps écoulé en secondes depuis le début de la tentative. Les rapports de benchmark comprennent aussi leurs propres mesures de ressources et de débit. [Collecte des mesures](../../imaging/workshop_ml/resources.py) · [Mise à jour des tâches dans le portail](../../website/jobs.py)

| Mesure | Portée et interprétation |
| --- | --- |
| Temps écoulé et CPU | Durée réelle, temps processeur en secondes et utilisation moyenne du processeur depuis le début de la tentative. L’utilisation peut dépasser 100 % lorsque plusieurs cœurs travaillent simultanément. |
| RAM | Mémoire résidente au dernier relevé et maximum observé, en Mio. Le processus est échantillonné toutes les secondes et à chaque rapport. Un pic plus bref peut survenir entre deux relevés. |
| GPU et NPU | La tâche consigne le périphérique affecté et, si disponibles, la mémoire allouée par le processus PyTorch et son maximum en Mio. Le taux d’utilisation concerne l’ensemble du périphérique, y compris les autres applications. Seuls les compteurs disponibles figurent dans les résultats. MLflow conserve le périphérique dans les paramètres et les derniers relevés dans les métriques. |
| Stockage | Capacité totale, utilisée et disponible en Gio sur le système de fichiers du répertoire temporaire de calcul. Selon le système d’exploitation, les compteurs du processus indiquent aussi les Mio lus et écrits pendant la tentative. La capacité est partagée avec les autres utilisateurs du même système de fichiers. |
| Réseau | Octets reçus par l’application pour les données d’entrée, les points de contrôle, les contributions et les réponses Orthanc, plus les octets de résultats confiés au transport HTTP. Les totaux excluent les surcoûts du protocole, les requêtes de contrôle du portail et le trafic gRPC natif de Flower. En cas d’interruption du transfert, le compteur peut inclure des octets dont le serveur n’a pas accusé réception. |

Le portail accepte les mesures du seul processus autorisé qui détient le bail en cours. Une nouvelle tentative ouvre une série de mesures distincte. Les métriques sont numériques. Dans **Activité de l’espace**, le propriétaire peut consulter, pour l’hôpital ou l’équipe sélectionnée, l’heure, l’identifiant de l’utilisateur, l’action, le code HTTP et la durée en millisecondes. Les interrogations périodiques de progression et les appels des services sont exclus. Le journal ne conserve ni image, ni question, ni jeton d’invitation, ni corps de requête, ni URL complète. Chaque établissement fixe les règles d’accès, d’export et de conservation. [Journal d’activité](../../website/activity.py) · [Accès aux dossiers médicaux](medical-records.md)
