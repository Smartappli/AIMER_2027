<a id="literature-search-and-experiment-tracking"></a>

# Recherche documentaire et suivi des expériences

[English](../observabilite.md) · **Français** · [Nederlands](../nl/observabilite.md) · [Deutsch](../de/observabilite.md)

<a id="corpus-and-retrieval"></a>

## Corpus et extraction

Le service de la connaissance indexe les documents dans PostgreSQL et les vecteurs dans Qdrant provenant timm, SMP et les résumés scientifiques stockés dans `imaging/evidence/`. L'architecture et les tableaux papier dans la documentation étiquetée timm identifient les familles de modèles. Chaque référence indique si elle décrit une architecture, une famille, une variante de poids ou une méthode d'évaluation. Un papier de famille peut couvrir plusieurs modèles. [la documentation](https://huggingface.co/docs/timm/)

Le connecteur LangChain arXiv récupère les enregistrements par identificateur. Le connecteur PubMed récupère les données PMIDs examinées par Entrez EFetch. La liste d'autorisation PubMed et les informations de réutilisation sont en `imaging/tools/refresh_literature.py`. Le corpus comprend *Le Décathlon de Segmentation Médicale* par Michela Antonelli et ses collègues comme référence d'évaluation pour la segmentation. Les informations relatives à l'attribution de l'article et à la licence sont enregistrées dans `articles.json`. arXiv distribue des métadonnées descriptives sous CC0. [Article et licence](https://pmc.ncbi.nlm.nih.gov/articles/pmid/35840566/) · [termes de l'API arXiv](https://info.arxiv.org/help/api/tou.html)

Rafraîchir à partir de `imaging/` avec accès réseau.

```sh
uv run --locked --extra rag python tools/refresh_literature.py
uv run --locked --extra rag python -m workshop_ml.catalog
```

La récupération locale fonctionne hors ligne. Le catalogue arXiv et les agents PubMed fonctionnent simultanément lorsque la découverte en direct est activée. L'agent de preuve vérifie les résultats de l'étude et compare la publication en direct IDs à des citations de catalogue. Lorsque `OLLAMA_URL` et `OLLAMA_MODEL` sont configurés, le générateur privé peut classer les candidats à partir des preuves récupérées. La réponse indique s'il a appliqué une sélection validée. Le rendement clinique exige une évaluation distincte de la population visée [Vocabulaire de récupération et OMOP](knowledge.md#verify-a-running-search).

<a id="langfuse-traces"></a>

## Langfuse traces

Ensemble `LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY` et `LANGFUSE_SECRET_KEY` pour le service de la connaissance. Recréez ce service et recherchez le catalogue scientifique **. En Langfuse, ouvrir une trace `literature-rag` pour une recommandation ou `literature-search` pour une demande de recherche seulement. La durée de l'étape de rapport, la disponibilité des sources, le nombre de correspondances et la citation publique IDs. Une recommandation indique également si la génération privée a contribué. Le callback omet le texte de requête, les invites, le texte généré et les images. [Observations concernant la languefruse](https://langfuse.com/docs/observability/overview)

Une question de méthode traitée par le CAG produit une trace `cag-agent` avec `route=cag` et `generation_status=applied`. En cas d’échec, la trace `literature-rag` contient `cag_status`. L’appel CAG et les lectures optionnelles du graphe et des vecteurs partagent le même délai, y compris la recherche d’encodeurs et de passages PDF. Les métadonnées exportées se limitent aux statuts et compteurs prévus. Les prompts, le texte du guide et le contenu des KB privées en sont exclus.

<a id="mlflow-experiments"></a>

## MLflow expériences

Réglez `MLFLOW_TRACKING_URI=http://mlflow:5000` en `.env` et lancez le profil de suivi.

```sh
docker compose --profile tracking up -d --build mlflow portal alpha-worker beta-worker gamma-worker
```

Ouvrir [localhost:5000](http://localhost:5000). Chaque `aimer/tenant-<id>` groupe d'expériences que le locataire tente. Le travailleur reçoit le locataire ID même lorsqu'un hôpital traite son équipe. Chaque tentative enregistre la tâche, la version PyTorch, la durée et l'état final. La segmentation enregistre l'encodeur, le décodeur, les époques et la perte d'entraînement. Flower enregistre la perte d'évaluation locale par tour. Compter les totaux d'images et de plans.

Le local MLflow UI est destiné aux opérateurs. Configurer MLflow l'authentification et l'autorisation ou gérer un serveur privé par établissement avant d'accorder un accès direct aux utilisateurs de l'hôpital. Le volume `mlflow-data` contient des métadonnées de suivi. Les images, les points de contrôle et les résultats au niveau des cas restent dans leur stockage désigné. [Suivi du flux de ML](https://mlflow.org/docs/latest/ml/tracking/)

Définir `MLFLOW_TRACKING_URI` dans le processus de référence pour enregistrer le protocole synthétique public `aimer/benchmark/comptage`. Il enregistre le commit, les hachages de protocole, la précision, le rappel, l'erreur absolue et la latence. Pour un manifeste privé, définissez `MLFLOW_BENCHMARK_EXPERIMENT` pour sélectionner explicitement la destination.

Le replay à trois hôpitaux enregistre chaque exécution réussie à `aimer/benchmark/poisoning`. Comparer `subtle.detection.rate`, `coordinated.detection.rate` et `rounds.false_positive.rate` avec leurs frères et sœurs `.total`, `.low95` et `.high95`. Le paramètre `series` identifie la cohorte et la politique, et `step_N_commit` identifie chaque point historique. Un échec d'écriture de suivi échoue à la référence. [Reproduisez la cohorte et ouvrez l'assurance-chômage de suivi](benchmark.md#three-hospital-poisoning-detection)

<a id="worker-resources-and-network-traffic"></a>

## Ressources des travailleurs et trafic réseau

Ouvrez l'atelier d'imagerie du propriétaire pour voir le dernier échantillon à côté de chaque travail. Les travailleurs envoient des mesures avec progrès, battements de cœur et mises à jour terminales en utilisant le bail actuel. Lorsque le suivi est configuré, MLflow enregistre un lot de mesures des ressources sur chaque battement de cœur 30-seconde et un instantané final pour les tentatives réussies et ratées. L'étape est franchie quelques secondes dans cette tentative. Les artefacts de référence comprennent leur propre instantané des ressources locales et les champs traités par seconde. [Échantillonnage des travailleurs](../../imaging/workshop_ml/resources.py) · [Mises à jour d'emploi du portail](../../website/jobs.py)

| Mesure | Portée et interprétation |
| --- | --- |
| Temps écoulé et CPU | Les secondes de mur, le processus CPU secondes et la moyenne CPU utilisation depuis le début de la tentative. Plusieurs cœurs actifs CPU peuvent donner une valeur supérieure à 100%. |
| RAM | Ensemble de résidents actuels et de résidents échantillonnés les plus élevés en MIB. Le processus est échantillonné toutes les secondes et lorsqu'un rapport est envoyé. Des pics très courts peuvent survenir entre les échantillons. |
| GPU et NPU | Le travail enregistre l'appareil assigné, la mémoire allouée par son processus PyTorch et le pic de la tentative en MiB lorsque l'exécution les expose. L'utilisation du matériel est un pourcentage à l'échelle de l'appareil et peut inclure d'autres applications. Les compteurs non pris en charge sont omis. MLflow enregistre l'appareil comme paramètre d'exécution et les compteurs numériques avec l'instantané final. |
| Stockage | Total, utilisé et gratuit GiB sur le système de fichiers contenant le répertoire temporaire worker. Lorsque le système d'exploitation les expose, les compteurs de lecture et d'écriture donnent MIB transféré au cours de la tentative. La capacité est partagée avec d'autres utilisateurs de ce système de fichiers. |
| Réseau | Octets d'application reçus pour les entrées d'emploi, points de contrôle, contributions et réponses Orthanc, plus octets de résultat remis au transport HTTP. Les totaux excluent les frais généraux de transport, les demandes de contrôle de portail et le trafic gRPC natif FlowerS. Un téléchargement interrompu peut inclure des octets que le serveur n'a jamais reconnus. |

Le portail n'accepte les ressources que du travailleur visé avec le bail actuel et commence un nouvel échantillon en réessayer. Les métriques ne contiennent que des nombres. La page propriétaire ** activité Espace de travail** liste l'heure, l'utilisateur ID, l'action nommée HTTP résultat et les millisecondes écoulées. Les actions sont dirigées vers l'hôpital ou l'équipe actuelle. Les appels de vote et de service API sont exclus. Le journal ne stocke pas d'image, de texte de requête, de jeton d'invitation, de corps de demande ou complet URL. Définir les politiques d'accès, d'exportation et de conservation de ces dossiers de vérification [Journal Espace de travail](../../website/activity.py) · [Accès aux objets médicaux](medical-records.md)
