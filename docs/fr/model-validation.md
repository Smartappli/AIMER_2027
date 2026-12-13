<a id="research-model-release-and-practical-exercises"></a>

# Diffusion de modèles de recherche et exercices pratiques

[English](../model-validation.md) · **Français** · [Nederlands](../nl/model-validation.md) · [Deutsch](../de/model-validation.md)

Après connexion, ouvrez **Workshop de démonstration** dans l’en-tête de l’établissement. Chaque membre peut ajuster le seuil d’un détecteur, compter les objets manqués, comparer les résultats d’Alpha, Beta et Gamma et suivre l’évolution des erreurs de comptage. La progression est conservée dans la session. Ces exercices utilisent des données synthétiques, sans lancer d’entraînement. Vous pouvez choisir le français, l’anglais, le néerlandais ou l’allemand.

Dans le premier exercice, choisissez 50 % et actualisez les détections. Repérez les symboles encadrés. Ouvrez **Comparer la précision et le rappel**, puis refaites l’essai à 60 %. Quelle détection disparaît ? La précision indique la part des détections correctes parmi toutes les détections. Le rappel indique la part des objets détectés parmi tous les objets annotés.

Dans les deux exercices suivants, prenez une décision, puis vérifiez le calcul. Comparez la variation de chaque hôpital à la moyenne qui donne le même poids aux trois sites. Un établissement franchit-il la limite ? Pour le comptage, vérifiez le protocole avant de diviser l’erreur absolue totale par le nombre d’images. Dans cet exercice, un résultat issu d’un protocole différent ne permet pas de conclure à une amélioration par rapport à A.

Dans l’atelier d’imagerie, **Historique de validation** donne au propriétaire accès aux examens de ses modèles, aux motifs de quarantaine et aux fiches JSON-LD. Une modification du profil, de l’hôpital, de l’appareil ou de l’empreinte de la politique ouvre une nouvelle série de comparaisons. En parallèle, la CI mesure les résultats et la durée du benchmark de comptage sur un jeu synthétique, un point de contrôle et un protocole dont les versions sont fixées. [Référence de comptage](benchmark.md).

Chaque mesure renvoie à la fiche JSON-LD de son exécution. **Candidat moins référence** compare deux valeurs du même examen. **Candidat moins candidat précédent** renvoie à l’exécution précédente disposant d’une valeur du candidat dans la même série. L’ordre suit la date de création du traitement, puis son identifiant lorsque les dates coïncident. Une mesure manquante apparaît comme indisponible. Une empreinte de politique absente ou invalide exclut la mesure des comparaisons historiques. Les écarts sont exprimés dans l’unité de la métrique. Par exemple, un Dice qui passe de 0,80 à 0,85 augmente de 0,05.

La fiche JSON-LD reprend les réglages enregistrés pour la tâche. Pour la segmentation locale ou fédérée, elle indique l’encodeur, le décodeur et le nombre d’époques locales configuré. Pour l’entraînement du détecteur, elle indique le nombre d’époques configuré. Elle distingue l’agrégation et le comptage par inférence, deux opérations sans entraînement local. Lorsque le suivi MLflow est activé, son champ `operation` et ses paramètres suivent la même distinction. Le nombre d’époques demandé figure dans la configuration. Vérifier combien ont été achevées demande d’examiner l’exécution. L’item 25 de CLAIM demande de décrire la procédure d’entraînement et ses hyperparamètres. [CLAIM 2024, item 25](https://rsna.github.io/claim/item-25.html)

Pour chaque candidat, l’historique indique quels hôpitaux ont signalé une alerte sur le jeu de validation indépendant, pour quelle métrique et combien de votes la règle exige. Un hôpital compte une fois par métrique et par règle, même si plusieurs appareils franchissent le seuil. Ainsi, deux votes restent insuffisants pour une règle qui en exige trois. Un motif distinct signalé par un seul hôpital peut aussi bloquer la diffusion. La fiche JSON-LD conserve les codes de motif de chaque site et inclut `holdout_warnings` lorsque le rapport fournit ce champ. Son absence dans un ancien rapport empêche de reconstituer le vote de chaque site. L’historique et la décision de diffusion utilisent la même fonction de comptage pour que le propriétaire puisse vérifier les éléments de la décision. La mesure 2.8 du guide AI RMF du NIST recommande de documenter les risques liés à la transparence et à la responsabilité. Les seuils de vote proviennent de la politique de diffusion du projet. [NIST AI RMF Playbook, MEASURE 2.8](https://airc.nist.gov/airmf-resources/playbook/measure/)

Dans **Historique de validation**, le propriétaire de l’établissement peut choisir **Prendre en charge la quarantaine** après lecture des rapports. Le portail consigne le compte et la date de la première prise en charge. Le modèle reste bloqué. Vérifiez les motifs et la version des données avec les établissements concernés avant de soumettre un candidat corrigé à une nouvelle validation indépendante. Cette trace applique la recommandation du NIST sur la consignation des actions d’investigation. [NIST SP 800-61 Rev. 3, RS.AN-06](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r3.pdf)

Chaque fiche de l’historique indique quand le traitement a été créé et quand le portail a enregistré sa première décision de validation. Dans le JSON-LD, le champ `dateCreated` à la racine indique la création du traitement. Le compte rendu dans `subjectOf` possède sa propre date `dateCreated`, car Schema.org rattache cette propriété à la création d’une œuvre. Un nouvel envoi du même rapport conserve la première date. Pour les rapports anciens, le portail affiche « Indisponible » et omet la date du compte rendu dans l’export. Chaque heure affichée est accompagnée de son fuseau. [Schema.org, dateCreated](https://schema.org/dateCreated) · [Schema.org, DigitalDocument](https://schema.org/DigitalDocument)

<a id="four-release-controls"></a>

## Quatre contrôles avant la diffusion

| Contrôle | Preuves et conséquences |
| --- | --- |
| Provenance de l’entraînement | Comparez l’empreinte des images et annotations, le nombre réel d’échantillons et la répartition des classes au manifeste approuvé par le responsable local. Vérifiez que deux personnes distinctes ont examiné les données et mesurez les écarts par rapport à la répartition précédente. Une dérogation ne vaut que pour l’empreinte approuvée. |
| Intégrité et influence des mises à jour | Exigez des tenseurs compatibles aux valeurs finies. Comparez la norme L2 relative de la mise à jour à une référence de confiance. Limitez à la moitié le poids effectif de chaque établissement dans la moyenne. Flower rattache chaque mise à jour native à un hôpital inscrit et à un défi unique pour le tour. |
| Performances indépendantes | Chaque hôpital évalue le candidat figé et le modèle de référence sur un jeu de validation enregistré séparément. Vérifiez qu’aucun patient ni aucune empreinte d’image ne figure parmi les données locales d’entraînement. Mesurez, par appareil, le Dice pour la segmentation ou le rappel après appariement et l’erreur absolue moyenne de comptage pour la détection. |
| Reconstruction de l’agrégat et attribution | Reconstruisez l’agrégat avec les contributions et les effectifs approuvés. Comparez les valeurs des tenseurs, les tampons conservés et les métadonnées. Si un agrégat à trois sites présente une anomalie, évaluez les variantes en omettant chaque hôpital à tour de rôle. En l’absence du diagnostic requis, le point de contrôle reste bloqué. |

Chaque évaluateur utilise ses propres identifiants. Le nœud qui a entraîné un modèle ne peut pas en autoriser lui-même la diffusion. Le service de diffusion fige la tentative, recueille les trois rapports et transmet sa décision au portail. Seul un modèle approuvé peut faire avancer l’étude ou être téléchargé comme résultat validé.

Le service consigne chaque quarantaine dans un journal SQLite local avant de la transmettre à l’expérience MLflow `aimer/model-quality`. Conservez le volume `quality-audit` et surveillez la file des alertes en attente. Activez le profil de suivi Compose ou faites pointer `MLFLOW_TRACKING_URI` vers un serveur autorisé. En cas d’interruption du service, la diffusion reste en attente jusqu’à ce qu’un processus puisse reprendre le bail.

<a id="poisoning-detection-tests"></a>

## Essais de détection d'empoisonnement

Alpha, Beta et Gamma peuvent chacun approuver le modèle, opposer un veto ou ne produire aucun rapport. Le test du portail soumet les 27 combinaisons par l’API de diffusion. Une seule autorise la diffusion du point de contrôle. Sept dossiers complets conduisent à une quarantaine. Les 19 dossiers incomplets restent en attente. Toute approbation doit concorder avec les rapports des sites. [Essais d'API de publication](../../website/test_release.py)

| Ce que les tests varient | Ce qu'ils vérifient |
| --- | --- |
| Annotations d’entraînement et provenance | La modification d’un masque exige un nouvel examen dans chaque hôpital, même lorsque les effectifs par classe restent identiques. Les tests couvrent les doublons d’évaluateurs, le seuil de dérive des classes et la dérogation attachée à un inventaire précis. |
| Tenseurs soumis et poids des contributions | Un tenseur, un effectif, une identité de site ou une signature de tour invalide bloque la diffusion. Des essais à deux et trois sites vérifient le plafond de pondération d’un hôpital dans le tenseur effectivement agrégé. |
| Jeux de validation indépendants | Une image ou un patient commun, un masque de référence modifié ou un jeu de validation vide entraînent chacun un échec distinct. Les tests de segmentation vérifient les valeurs limites du Dice et de la mise à jour. Un détecteur Ultralytics et un témoin non entraîné servent à vérifier le rappel et l’erreur absolue moyenne du comptage sur des images synthétiques. |
| Reconstruction de l’agrégat | Les tests détectent un tampon d’entiers figé qui a changé malgré des poids entraînables identiques, les contributeurs absents ou en double et les effectifs non vérifiés. Si le diagnostic qui exclut un hôpital à tour de rôle échoue, la quarantaine initiale reste en vigueur. |
| Pannes et reprise | Un évaluateur indisponible, des résultats par appareil incomplets, une politique modifiée ou des chiffres inexploitables laissent la diffusion en attente. Flower conserve le dernier modèle approuvé en mémoire et sur disque. Les tests du journal couvrent les pannes de MLflow, les nouvelles tentatives et la déduplication. |
| Diffusion selon le mode de l’étude | L’entraînement individuel isole la version refusée. L’entraînement successif s’arrête au site précédent si sa version est refusée. En moyenne fédérée, le téléchargement et le tour suivant sont bloqués dans les trois hôpitaux. |

Exécutez les scénarios d'imagerie de `imaging/` avec `uv run --locked python -m unittest discover -s tests -p test_poisoning_detection.py`. À partir de la racine du dépôt, `uv run --locked python manage.py test website.test_release website.test_studies` exécute les cas portails contre PostgreSQL. Les appareils utilisent des images synthétiques et des seuils de recherche inscrits. Une étude de validation spécifique au site est nécessaire pour estimer la sensibilité et les taux faux positifs sur les données hospitalières [Scénarios d'imagerie](../../imaging/tests/test_poisoning_detection.py) · [Essais Native Round et MLflow](../../imaging/tests/test_model_review.py) · [Essais en mode d'étude](../../website/test_studies.py)

<a id="enroll-a-policy"></a>

## Enregistrer une politique de validation

Montez le répertoire privé d’évaluation de chaque site séparément de ses données d’entraînement. Par exemple, une étude de comptage utilise `review/alpha/v1/count/policy.json`, avec des dossiers correspondants pour Beta et Gamma. Les profils de segmentation sont nommés `<decoder>-<encoder>`. Pour le comptage, montez le modèle local de confiance `count.pt` en lecture seule sur chaque site d’évaluation et sur le volume central de référence utilisé pour l’agrégation. Avec Flower natif, enregistrez `review/reference/segmentation.safetensors` comme modèle initial approuvé. Attribuez des jetons uniques d’après le fichier d’environnement fourni. Utilisez TLS et des identités d’opérateur distinctes pour les établissements.

Renseignez ces champs avant toute soumission d’une tâche d’entraînement. Le processus d’entraînement doit disposer uniquement d’un accès en lecture, si nécessaire, à la politique et aux jeux de validation.

| Champ | Contenu attendu |
| --- | --- |
| `baseline`, `baseline_sha256` | Chemin relatif du point de contrôle de référence et empreinte SHA-256 vérifiée par le responsable local de la recherche. |
| `datasets` | Table indexée par l’identifiant local enregistré du jeu de données, ou par `uploads` ou `federation` selon la tâche. Chaque entrée contient `version`, `fingerprint`, `samples`, `class_counts`, `previous_class_counts`, `reviewers`, `patients` et `image_hashes`. Une dérive de classe explicitement approuvée peut renseigner `reviewed_drift` avec l’empreinte validée. |
| `holdout` | Liste des cas avec pseudonyme du patient, identifiant pseudonyme de l’appareil, `image` et `image_sha256`. Pour la segmentation, ajoutez `mask` et `mask_sha256`. Pour la détection, `planes` contient pour chaque plan des tableaux `[class,x0,y0,x1,y1]` avec l’indice de classe et les coordonnées du cadre en pixels. |
| `limits` | Limites positives ou nulles pour `class_shift`, `relative_update` et les variations admises de `dice` en segmentation, de `recall` et `mae` en comptage. L’équipe valide ces seuils et détermine la taille nécessaire des jeux de validation. |
| `count_options` | Paramètres de comptage facultatifs à fixer dans le protocole approuvé, dont `confidence`, `tile`, `overlap_px` et `iou`. |
| `corroboration` | Seuil d’avertissement facultatif pour une métrique mesurée sur les données de validation. Par exemple, avec `limits.dice` à 0,055, `{"dice": 0.0275}` signale une baisse du score de Dice supérieure à 0,0275. |

Inscrivez chaque fichier image une seule fois dans le jeu de validation de l’établissement. L’évaluateur vérifie le SHA-256 du fichier, puis son unicité parmi tous les appareils du jeu avant de mesurer les deux modèles. Une répétition entraîne la quarantaine du candidat avec le motif `duplicate_holdout_image`. Le rapport préserve la confidentialité du nom de fichier, du pseudonyme du patient et de l’empreinte de l’image. Plusieurs images distinctes d’un patient, les coupes d’un même volume et la réutilisation du jeu pour comparer d’autres modèles restent possibles. Le contrôle porte sur les copies identiques octet pour octet. Gröger et ses collègues expliquent que les doublons peuvent donner un poids excessif à certaines observations lors de l’évaluation. [Gröger et al., NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/hash/a7ce9b6a4db012cdaac28dd48989a17d-Abstract-Datasets_and_Benchmarks_Track.html)

Deux hôpitaux qui signalent une baisse de la même métrique pour le même candidat déclenchent sa mise en quarantaine. Plusieurs scanners d’un hôpital comptent pour une seule voix. Un seul dépassement du seuil impératif d’un hôpital bloque toujours la diffusion. Faites approuver les seuils dans la politique de chaque site avant l’entraînement. Le profil synthétique relève également les limites de variation de la fréquence des classes et de la norme de mise à jour. Un changement qui dépasse uniquement une ancienne limite peut ainsi échapper au contrôle. Vérifiez ces limites sur des cas locaux évalués indépendamment.

Pour une étude évaluée par trois hôpitaux indépendants, le profil de concordance accepte deux seuils pour la même métrique. Avec une limite impérative de Dice de 0,06, `{"dice": {"two_sites": 0.04, "three_sites": 0.02}}` bloque le candidat si deux hôpitaux perdent chacun plus de 0,04 ou si les trois perdent chacun plus de 0,02. Une baisse supérieure à 0,06 dans un seul hôpital bloque toujours la diffusion.

Utilisez la même implémentation d’inventaire canonique que l’entraîneur dans `workshop_ml.quality_data`. Vérifiez séparément la population, les annotations et les droits sur les données. Les empreintes lient l’inventaire examiné aux octets effectivement lus pendant l’entraînement. Les jeux de test illustrent un enregistrement synthétique complet pour les deux types de modèles. Les jeux de validation, les identités et les images brutes restent dans l’établissement évaluateur.

Avant de charger un modèle Ultralytics de confiance, approuvez son empreinte SHA-256. Fournissez-la dans `COUNT_WEIGHTS_SHA256` ou dans un fichier en lecture seule `count.pt.sha256` à côté de `count.pt`. Le chargeur vérifie une copie privée avant de la transmettre à Ultralytics. Seule la personne responsable des modèles dans l’établissement peut modifier l’empreinte approuvée. Les participants fédérés échangent des fichiers safetensors.

<a id="investigate-a-change-in-category-labels"></a>

### Vérifier un modèle avant sa réutilisation

Le portail accompagne le modèle parent et chaque contribution d’un tour d’étude du SHA-256 de leur approbation précédente. Le worker d’entraînement et le service indépendant de validation calculent l’empreinte de chaque fichier pendant son téléchargement. L’entraînement, l’agrégation ou l’évaluation exigent un fichier non vide correspondant à son empreinte enregistrée. Un écart met la tâche d’entraînement en échec ou laisse l’examen indépendant en attente. Une panne de transfert interrompt aussi la réutilisation et conserve son propre type d’erreur dans le journal du service.

Lorsqu’une ancienne approbation ne fournit aucune empreinte exploitable, choisissez un modèle dont l’approbation est vérifiable ou faites évaluer de nouveau le modèle. Déployez ensemble le portail et les deux workers pour que la tâche et ses lecteurs prennent en charge le contrôle. La comparaison rattache le fichier à une version approuvée et repose sur l’intégrité de l’approbation enregistrée. SLSA décrit cette comparaison comme une étape de vérification de la provenance et précise séparément les contrôles de signature et de confiance. [SLSA v1.2, vérification des artefacts, étape 1](https://slsa.dev/spec/v1.2/verifying-artifacts)

<a id="study-poisoning-profiles"></a>

### Enregistrer les profils proposés dans l’étude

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

## Examiner un changement d’étiquettes de classe

Le benchmark à trois hôpitaux relève des faux positifs lorsque la composition des cas change sans anomalie et mesure la sensibilité aux incidents de fréquence et de codage des classes. Un changement de prévalence peut être réel. Si une table de correspondance approuvée indépendamment confirme une erreur de codage, corrigez la source dans une nouvelle version du jeu de données. Reprenez l’entraînement au dernier point de contrôle approuvé, puis répétez l’examen sur les trois sites. Un cas dont l’étiquette reste ambiguë demeure en quarantaine. [Protocole de mesure et niveau de référence](benchmark.md#three-hospital-poisoning-detection)

<a id="explain-a-case-locally"></a>

## Expliquer un résultat sur le site

Le [plan de vérification des cartes d'occlusion](../plans/explicabilite-occlusion.fr.md) détaille les paramètres, les tests et les publications qui motivent les choix du projet.

Dans l’environnement d’imagerie, exécutez `python -m workshop_ml.explain reviewed.safetensors image.png annotation.png private-output --patch 0` avec un modèle de segmentation binaire déjà évalué, une image et son masque aligné. La commande produit une carte de probabilité du premier plan, une carte de sensibilité à l’occlusion avec valeurs signées et un fichier JSON contenant les coordonnées de la fenêtre d’entrée, l’empreinte du point de contrôle et les valeurs observées. Par défaut, chaque cellule de la grille est remplacée tour à tour par la moyenne de chaque canal. La carte montre comment varie alors la probabilité moyenne du premier plan dans la région annotée. Le rouge indique une baisse et le bleu une hausse. L’interprétation dépend de la région, de la perturbation et du prétraitement. Examinez les artefacts d’acquisition avec des spécialistes du domaine. Une telle carte ne suffit pas à établir une relation causale ou diagnostique.

La commande utilise `--grid 4 --baseline mean`. Pour comparer les remplissages, répétez la commande dans un autre répertoire de sortie avec `--baseline zero`, en gardant la même grille et la même annotation. Une grille de N cellules par axe nécessite une prédiction originale et N² prédictions perturbées. Dans `explanation.json`, `fill_values` contient les valeurs par canal dans le tenseur du modèle. Chaque rectangle inclut son bord gauche et son bord supérieur et exclut le droit et l’inférieur.

Pour la détection, le rapport JSON privé indique la classe, le score de confiance et le cadre de chaque instance dans les coordonnées en pixels du plan d’origine. Comparez les détections aux annotations et examinez les faux positifs et les objets manqués. Les images, les cartes et les rapports individuels restent dans l’environnement approuvé par l’établissement.

Pour la classification d’une image entière, le benchmark synthétique timm accepte `--explain-case N`, où `N` désigne un champ du jeu de test numéroté de 0 à 17. Il enregistre la classe prédite sur l’image d’origine, sa probabilité, la classe de référence et l’empreinte de l’évaluation. Chaque cellule indique comment l’occlusion modifie la probabilité de cette classe initiale, même si une autre classe devient la plus probable. Lisez la carte signée en regard de l’image d’origine et des valeurs numériques. Cette explication concerne le classifieur du benchmark. [Reproduire les deux essais](benchmark.md#compare-training-augmentation-and-explain-a-prediction)

Le fichier `roi.png` contient le masque utilisé pour le score, après redimensionnement (blanc pour les pixels inclus). `roi.foreground_pixels` en donne la surface en pixels. `source_window` situe la tuile dans le plan source. Les rectangles de la carte utilisent les pixels de l’entrée du modèle. En classification, utilisez `--explain-grid` et `--explain-baseline`. Pour comparer deux remplissages, vérifiez que `input_tensor.sha256`, `model_state_sha256` et la classe `target` coïncident. `evaluation_contrast` décrit la transformation du champ. En segmentation, comparez aussi les empreintes du point de contrôle et du masque.

[Agrégation chiffrée et garde des clés par trois hôpitaux](secure-aggregation.md).

## Comparer deux séries de masques binaires sur place

Depuis `imaging/`, créez un fichier `pairs.json` avec une entrée par image ou volume du jeu réservé. Utilisez un même pseudonyme local pour tous les examens d’une personne. Placez les trois masques sur la grille de l’image, en 0/1 ou 0/255. L’exemple décrit la structure à compléter avec vos fichiers. Le champ `mask` désigne l’annotation de référence.

```json
{"cases":[{"patient":"P1","image":"a.png","mask":"label.png","baseline":"first.png","candidate":"second.png"}]}
```

```sh
uv run --locked python -m workshop_ml.paired_masks pairs.json > comparison.json
```

La version 2 du rapport conserve les scores antérieurs. Sur les références positives, `positive_case_transitions.counts` compte les cas par ligne du modèle initial et colonne du candidat. `empty` désigne une prédiction vide, `disjoint` une région entièrement hors de la référence et `overlap` au moins un pixel commun. `no_overlap_fraction_on_positive_cases` regroupe les deux premiers états, calcule une fraction par patient puis la moyenne entre patients. Une baisse est favorable pour cette mesure. Un seul pixel commun ne suffit pas à valider le masque. [Exemple chiffré](../plans/decisions-atelier.fr.md)

Chaque patient pèse autant dans son groupe. Un écart positif de Dice en présence d’une cible favorise le candidat. Un écart positif de la proportion de cas négatifs avec au moins un pixel prédit favorise le modèle initial. Une estimation indisponible vaut `null`. L’intervalle exploratoire obtenu par bootstrap apparié peut être peu fiable sur un petit échantillon. Gardez le rapport sur le site. Cette analyse ne change pas les décisions de diffusion. [Méthode et limites](../plans/validation-scientifique.fr.md)
