# Détection et mitigation de l’empoisonnement des modèles

L’atelier dispose de manifestes d’entraînement, de jeux de validation par établissement et d’une décision de diffusion sur trois rapports. Une régression peut provenir d’un changement d’appareil, d’une erreur de données ou d’une intervention intentionnelle. La quarantaine suspend la diffusion le temps d’examiner les preuves. Le NIST situe l’empoisonnement au stade de l’entraînement et distingue plusieurs objectifs et conséquences possibles. [NIST AI 100-2 E2025](https://csrc.nist.gov/pubs/ai/100/2/e2025/final)

## Plan et critères de vérification

| Priorité | Changement dans AIMER | Critère observable |
| --- | --- | --- |
| 1. Réutilisation des modèles | Transmettre l’empreinte SHA-256 du rapport approuvé et vérifier les octets reçus avant d’utiliser un parent ou une contribution. | Un fichier différent ou une empreinte manquante interrompt l’opération. Un fichier identique à la version approuvée passe le contrôle. |
| 2. Qualité de la validation | Rechercher les images strictement identiques dans le jeu de validation d’un établissement, tous appareils confondus. | Une image répétée sous deux noms empêche le calcul du score. Des acquisitions distinctes d’un même patient peuvent être évaluées. |
| 3. Suivi d’une quarantaine | Permettre au propriétaire de consigner la prise en charge depuis l’historique de validation. | Le premier accusé est daté et attribué. Un second envoi conserve cette trace. Le téléchargement du modèle reste bloqué. |
| 4. Évaluation du détecteur | Comparer les profils sur les mêmes panels synthétiques et rendre visibles les écarts entre répétitions pour les fausses alertes et la détection globale. | Le rapport indique le nombre de comparaisons possibles, leur direction et la dispersion observée, y compris les égalités. |

## Justification des choix

- **Intégrité.** SLSA décrit la comparaison entre l’empreinte de l’artefact et celle de sa provenance. Dans AIMER, le point de confiance retenu est le rapport de diffusion déjà approuvé. Ce contrôle identifie une différence d’octets. La qualité des données d’origine relève des contrôles du manifeste et de la validation indépendante. [SLSA 1.2, vérification des artefacts](https://slsa.dev/spec/v1.2/verifying-artifacts)
- **Doubles comptes.** Gröger et ses collègues montrent comment des problèmes de qualité, dont les quasi-doublons, affectent l’évaluation de modèles d’image. Le contrôle choisi ici a un périmètre plus étroit et vérifiable localement avec les empreintes déjà calculées. Les images réencodées ou visuellement proches nécessitent une autre méthode. [Gröger et al., NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/hash/a7ce9b6a4db012cdaac28dd48989a17d-Abstract-Datasets_and_Benchmarks_Track.html)
- **Traçabilité.** Le NIST recommande de consigner les actions d’investigation et de protéger l’accès aux traces. AIMER enregistre le début de la prise en charge par le propriétaire. L’examen des causes et la décision sur une nouvelle version restent deux opérations distinctes. [NIST SP 800-61 révision 3, RS.AN-06](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r3.pdf)
- **Interprétation.** Morris, White et Crowther expliquent pourquoi la variabilité des résultats compte dans une étude de simulation. Le rapport AIMER décrit les écarts observés sur les panels effectivement comparés. La dépendance possible entre panels limite l’interprétation statistique. La performance en établissement demande une évaluation indépendante sur des données locales. [Morris et al., Statistics in Medicine, 2019](https://doi.org/10.1002/sim.8086)

Les [règles de diffusion](../fr/model-validation.md) décrivent les décisions opérationnelles. Le [guide des benchmarks](../fr/benchmark.md) précise comment lire les mesures expérimentales.

## Résultat sur les panels synthétiques du projet

Sur les 20 panels de graines 937100 à 937119, le profil V3 déclenche moins de fausses alertes que V2 sur 15 panels, autant sur 3 et davantage sur 2. Pour la détection globale des incidents, V3 en détecte moins sur 10 panels, autant sur 3 et davantage sur 7. Le choix du profil dépend donc aussi du coût d’un incident manqué. Ces résultats décrivent les données synthétiques du benchmark. [Protocole, dénominateurs et commande de reproduction](../fr/benchmark.md)

## Choix pour une prochaine étude fédérée

| Méthode étudiée dans la littérature | Condition d’évaluation dans AIMER |
| --- | --- |
| FLTrust entraîne un modèle de référence du serveur sur un petit jeu de données de confiance et utilise sa mise à jour pour pondérer les contributions. | Son évaluation demanderait un jeu d’entraînement de confiance autorisé pour cet usage et représentatif des appareils participants. Réserver les jeux de validation existants à la mesure indépendante. [Cao et al., NDSS 2021](https://www.ndss-symposium.org/ndss-paper/fltrust-byzantine-robust-federated-learning-via-trust-bootstrapping/) |
| L’agrégation robuste de Pillutla, Kakade et Harchaoui approche la médiane géométrique par des appels successifs à une opération de moyenne. | Le protocole chiffré actuel d’AIMER ouvre une somme convenue par les trois sites. Avant de changer ce protocole, mesurer le coût des échanges, les performances par appareil et les effets sur la confidentialité des résultats intermédiaires. [Pillutla et al., IEEE Transactions on Signal Processing, 2022](https://arxiv.org/abs/1912.13445) · [Protocole actuel d’AIMER](../fr/secure-aggregation.md) |

Avant de choisir un profil pour une étude hospitalière, fixer le coût acceptable en fausses alertes et en incidents manqués, puis consigner ces deux résultats avec leurs dénominateurs sur une cohorte indépendante autorisée. Les quarantaines demandent une relecture des causes. Une erreur d’annotation ou un changement de recrutement peut aussi les expliquer.
