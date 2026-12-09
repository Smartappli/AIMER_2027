<a id="research-model-release-and-practical-exercises"></a>

# Diffusion de modèles de recherche et exercices pratiques

[English](../model-validation.md) · **Français** · [Nederlands](../nl/model-validation.md) · [Deutsch](../de/model-validation.md)

Ouvert **Atelier pratique** à partir de l'en-tête authentifié de l'établissement. Tout membre de l'institution peut changer un seuil de détecteur synthétique, compter les objets manqués, juger un modèle sur Alpha, Beta et Gamma, et comparer l'erreur longitudinale de comptage. Les exercices utilisent les progrès de la session et ne créent aucun emploi de formation. Le sélecteur de langue couvre l'anglais, le français, le néerlandais et l'allemand.

**L'historique de la validation** dans l'atelier d'imagerie montre les commentaires d'un propriétaire modèle, les raisons de quarantaine et JSON-LD cartes. Un changement dans le profil du modèle, l'hôpital, l'appareil ou la politique commence une série de comparaisons différentes. Le point de référence de comptage mesure séparément un ensemble de données synthétiques, un point de contrôle et un protocole en CI, avec des mesures historiques stockées et des délais d'exécution [Référence de comptage](benchmark.md).

<a id="four-release-controls"></a>

## Quatre contrôles de libération

| Contrôle | Preuves et conséquences |
| --- | --- |
| Provenance de la formation | Correspondez à l'empreinte image/annotation observée, au nombre d'échantillons exacts et à l'histogramme de classe au manifeste examiné par l'intendant local. Vérifiez deux identités d'examinateurs distinctes et détectez les changements par rapport à l'histogramme précédent. Une renonciation à la dérive est liée à l'empreinte digitale approuvée exacte. |
| Mettre à jour l'intégrité et l'influence | Exiger des tenseurs finis compatibles, comparer la mise à jour relative de L2 avec un niveau de référence fiable et plafonner le poids moyen effectif de chaque institution à la moitié. Les mises à jour natives Flower sont liées à un hôpital inscrit et à un défi de ronde unique. |
| Résultats indépendants | Chaque hôpital évalue le candidat gelé et sa référence sur un holdout inscrit séparément. Vérifier le chevauchement avec la formation locale des patients ou des hachages d'image. Mesurer les dés pour la segmentation ou le rappel assorti et compter MAE pour la détection, divisés par dispositif. |
| Reconstruction et attribution globales | Reconstruire l'agrégat à partir des contributions approuvées et du nombre d'échantillons. Comparer les valeurs de tenseur, les tampons conservés et les métadonnées du modèle. Sur un agrégat de trois hôpitaux suspect, évaluer les solutions de rechange avec chaque contribution omise. Les diagnostics manquants ne libèrent pas le poste de contrôle. |

Chaque évaluateur accepte les demandes d'examen en utilisant son propre titre de compétence. Les travailleurs de la formation ne peuvent pas promouvoir leurs propres téléchargements. Le service de libération bloque la tentative, recueille les trois rapports et rend compte de la décision au portail. Un modèle en attente ou mis en quarantaine ne peut pas faire avancer une étude ou être téléchargé comme artéfact libéré. Chaque quarantaine est maintenue dans le journal local SQLite avant publication et rejouée à l'expérience MLflow `aimer/model-quality`. Exécutez le profil de suivi ou le jeu de caractères Compose MLFLOW_TRACKING_URI sur un serveur autorisé. Conservez le volume d'audit qualité et surveillez la file d'attente. Une interruption de service laisse la mainlevée en suspens jusqu'à ce que le bail puisse être réclamé à nouveau.

<a id="poisoning-detection-tests"></a>

## Essais de détection d'empoisonnement

Alpha, Beta et Gamma retournent chacun un laissez-passer, un veto ou aucun rapport. Le test d'intégration du portail soumet toutes les combinaisons 27 par la sortie API. Une combinaison libère le point de contrôle. Sept combinaisons complètes le placent en quarantaine. Les combinaisons 19 avec un rapport manquant laissent la libération en suspens. Une décision approuvée doit être en accord avec les rapports de site. [Essais d'API de publication](../../website/test_release.py)

| Ce que les tests varient | Ce qu'ils vérifient |
| --- | --- |
| Les annotations de formation et la provenance | Un masque révisé avec un nombre de classes identiques nécessite un nouvel examen à chaque hôpital. Les tests font appel à des examinateurs répétés, au seuil de la dérive de classe et à une renonciation liée à un inventaire particulier. |
| tenseurs soumis et pondérations des contributions | Les tenseurs non valides, le dénombrement des échantillons, l'identité du site et les signatures rondes bloquent la promotion. Des exemples de deux sites et de trois sites vérifient le plafond effectif du poids d'un hôpital par rapport au tenseur moyen réel. |
| Détentions indépendantes | Une image ou un patient partagé, un masque de référence modifié et un cache vide soulèvent des échecs distincts de révision. La segmentation fait l'exercice des seuils exacts de dés et de mise à jour. Un véritable Ultralytics détecteur et un rappel d'exercice de contrôle non entraîné et compter MAE sur des champs synthétiques. |
| Reconstruction globale | Un tampon entier gelé modifié est détecté même avec des poids d'entraînement identiques. Les contributeurs en double ou manquants et les dénombrements non vérifiés sont couverts. Lorsqu'un diagnostic d'abandon d'hôpital échoue, la quarantaine initiale s'applique toujours. |
| Défauts et recouvrement | Un évaluateur non disponible, des scores incomplets, une politique modifiée ou des preuves numériques inutilisables laissent la livraison en suspens. Flower conserve le dernier modèle approuvé en mémoire et sur disque. Les tests de la revue d'alerte couvrent MLflow pannes, réessayer et dédoublement. |
| Distribution dans chaque mode d'étude | La formation individuelle isole la version refusée, les arrêts successifs de l'entraînement au prédécesseur refusé et le téléchargement fédéré des blocs de moyenne et le tour suivant dans les trois hôpitaux. |

Exécutez les scénarios d'imagerie de `imaging/` avec `uv run --locked python -m unittest discover -s tests -p test_poisoning_detection.py`. À partir de la racine du dépôt, `uv run --locked python manage.py test website.test_release website.test_studies` exécute les cas portails contre PostgreSQL. Les appareils utilisent des images synthétiques et des seuils de recherche inscrits. Une étude de validation spécifique au site est nécessaire pour estimer la sensibilité et les taux faux positifs sur les données hospitalières [Scénarios d'imagerie](../../imaging/tests/test_poisoning_detection.py) · [Essais Native Round et MLflow](../../imaging/tests/test_model_review.py) · [Essais en mode d'étude](../../website/test_studies.py)

<a id="enroll-a-policy"></a>

## Inscrire une politique

Monter le répertoire d'examen privé de chaque site séparément des données de formation. Par exemple, une contre-étude utilise `review/alpha/v1/count/policy.json`, avec des dossiers correspondants pour Beta et Gamma. Utilisation des profils de segmentation `<decoder>-<encoder>`. Inclure un modèle de détecteur de confiance local en lecture seule comme `count.pt` à chaque montage d'examen et sur le montage central de référence pour l'agrégation du compteur. Pour native Flower, inscrire `review/reference/segmentation.safetensors` comme modèle initial de confiance. Fourniture de jetons uniques à partir de l'exemple environnemental. Utilisation TLS et identités d'opérateurs distinctes pour des institutions distinctes.

La politique a ces domaines requis. Prévoir avant de soumettre un emploi de formation et garder la politique et les cales en dehors des permissions écrites du formateur.

| Champ | Table des matières |
| --- | --- |
| référence, baseline_sha256 | Voie de contrôle de référence relative et SHA-256 vérifiée par l'intendant local de la recherche. |
| ensembles de données | Cartographie clé par la limace de données locale inscrite, ou `uploads` ou `federation` pour leurs tâches correspondantes. Chaque entrée contient une version, une empreinte digitale, des échantillons, class_counts, previous_class_counts, des évaluateurs, des patients et image_hashes. Un poste de classe explicitement accepté peut comprendre reviewed_drift égal à l'empreinte digitale approuvée. |
| Détention | Enregistrements avec pseudonyme patient et alias de dispositif, image et image_sha256. La segmentation ajoute un masque et mask_sha256. La détection ajoute des plans avec des tableaux par plan d'index de classe et des boîtes pixel-espace [class,x0,y0,x1,y1]. |
| limites | Limites non négatives pour class_shift relative_update et changements de performance autorisés (déduction pour segmentation, rappel et mae pour le comptage). L'équipe d'étude doit valider ces valeurs et établir des tailles de cale adéquates. |
| count_options | Paramètres de comptage fixes optionnels, y compris la confiance, le carrelage overlap_px et l'iou. Enregistrez-les avec le protocole approuvé. |
| `corroboration` | Seuil d’avertissement facultatif pour une métrique mesurée sur les données de validation. Par exemple, avec `limits.dice` à 0,055, `{"dice": 0.0275}` signale une baisse du score de Dice supérieure à 0,0275. |

Deux hôpitaux qui signalent une baisse de la même métrique pour le même candidat déclenchent sa mise en quarantaine. Plusieurs scanners d’un hôpital comptent pour une seule voix. Un seul dépassement du seuil impératif d’un hôpital bloque toujours la diffusion. Faites approuver les seuils dans la politique de chaque site avant l’entraînement. Le profil synthétique relève également les limites de variation de la fréquence des classes et de la norme de mise à jour. Un changement qui dépasse uniquement une ancienne limite peut ainsi échapper au contrôle. Vérifiez ces limites sur des cas locaux évalués indépendamment.

Pour une étude évaluée par trois hôpitaux indépendants, le profil de concordance accepte deux seuils pour la même métrique. Avec une limite impérative de Dice de 0,06, `{"dice": {"two_sites": 0.04, "three_sites": 0.02}}` bloque le candidat si deux hôpitaux perdent chacun plus de 0,04 ou si les trois perdent chacun plus de 0,02. Une baisse supérieure à 0,06 dans un seul hôpital bloque toujours la diffusion.

Utiliser le même inventaire canonique de formation que le formateur `workshop_ml.quality_data`. Examiner la population réelle, les étiquettes et les droits de données de façon indépendante. Les répertoires lient l'inventaire examiné aux octets vus par la formation. Les luminaires à fumée illustrent une inscription synthétique complète pour les deux types de modèles. Les retenues, les identités et les images brutes demeurent à l'établissement d'évaluation.

Approuver le SHA-256 de chaque gabarit de confiance Ultralytics avant de le charger. Fournir le digest vérifié en COUNT_WEIGHTS_SHA256 ou un fichier en lecture seule nommé `count.pt.sha256` à côté de `count.pt`. Le chargeur vérifie une copie privée avant de la transmettre à Ultralytics. Seul le dépositaire modèle de l'institution peut modifier le répertoire approuvé. Échange de participants fédérés safetensors.

<a id="investigate-a-change-in-category-labels"></a>

<a id="study-poisoning-profiles"></a>

### Inscrire les profils proposés dans une étude

Avant de valider le modèle de départ, le responsable de recherche de chaque hôpital inscrit les profils pris en charge dans son propre `policy.json`. L’empreinte SHA-256 enregistrée avec le modèle fixe la version de ce fichier pour toute l’étude, y compris les rondes suivantes et les agrégats. Pour ajouter un profil à une politique déjà approuvée, inscrivez une nouvelle version et faites valider un modèle de départ sous cette politique.

Cet extrait propose les deux choix pour une politique de segmentation synthétique dont `limits.dice` vaut 0,06. Déterminez les seuils sur des données locales de validation indépendantes. Chaque site conserve ses propres limites impératives.

```json
{
  "poisoning_profiles": {
    "v2": {"dice": 0.03},
    "v3": {"dice": {"two_sites": 0.04, "three_sites": 0.02}}
  }
}
```

Pour le dénombrement, configurez `recall` et `mae` dans chaque profil. V2 utilise un seuil par métrique. V3 utilise `two_sites` et `three_sites` pour chacune. Les seuils d’avertissement doivent être positifs et inférieurs à la limite impérative correspondante. Le seuil applicable à trois sites doit être inférieur à celui applicable à deux sites.

Les études créées avant l’introduction du choix conservent leur politique initiale. Un hôpital peut attester le profil choisi avec un ancien champ `corroboration` si ses règles correspondent entièrement au profil et aux métriques du modèle. En présence du champ `poisoning_profiles`, le profil choisi doit y figurer. Un profil absent, une configuration incompatible ou une empreinte modifiée bloque la diffusion.

## Étudier un changement d'étiquettes de catégorie

Le critère de référence à trois hôpitaux signale des faux positifs sur les changements bénins de la composition des cas et la sensibilité aux incidents de fréquence et de codage des catégories. Un changement de prévalence peut être authentique. Si les évaluateurs confirment une erreur de codage par rapport à une cartographie d'étiquette approuvée de façon indépendante, corrigez la source dans une nouvelle version de l'ensemble de données, reformez-vous à partir du dernier point de contrôle approuvé et répétez l'examen sur trois sites. L'ambiguïté de l'étiquette non résolue demeure en quarantaine. [Protocole de mesure et niveau de référence](benchmark.md#three-hospital-poisoning-detection)

<a id="explain-a-case-locally"></a>

## Expliquez un cas localement

Dans l'environnement d'imagerie, exécuter `python -m workshop_ml.explain reviewed.safetensors image.png annotation.png private-output --patch 0`. Utilisez un modèle de segmentation binaire révisé et une image et un masque alignés. La commande écrit une carte des probabilités de premier plan, une carte d'occlusion-sensibilité signée et JSON avec les coordonnées entrées-fenêtres, le digest de points de contrôle et les valeurs mesurées. Il mesure le changement de la probabilité moyenne de premier plan à l'intérieur de la région annotée lorsque chaque cellule de grille est remplacée par la moyenne par canal. Le rouge indique une diminution de probabilité et le bleu une augmentation. Les valeurs dépendent de la perturbation ROI et du prétraitement. Étudier les artefacts d'acquisition et valider avec des experts du domaine. Une carte thermique n'établit pas de relation causale ou diagnostique.

Pour la détection, le comptage privé JSON enregistre la classe, la confiance et la zone de délimitation de chaque instance dans les pixels source-plan. Inspecter le champ annoté aux côtés des détections proposées et examiner les objets faux positifs et manqués. Conserver les images, cartes et rapports exportés au niveau des cas dans l'environnement approuvé de l'institution.

Pour la classification de l'image entière, la référence synthétique timm accepte `--explain-case N` pour un champ retenu numéroté 0–17. Il enregistre la classe, la probabilité, la classe de référence et l'empreinte d'évaluation originale prédite. Chaque cellule d'occlusion mesure le changement de probabilité pour cette même classe originale, même si une classe différente devient la nouvelle prédiction. Lisez la carte signée avec le champ original et les valeurs numériques. Cette explication s'applique actuellement au classificateur de référence [Reproduisez les deux pistes](benchmark.md#compare-training-augmentation-and-explain-a-prediction).

[Agrégation chiffrée et garde des clés par trois hôpitaux](secure-aggregation.md).
