# Préparer les données et lancer un traitement de modélisation

## Plan de livraison

| Priorité | Situation observée le 11 décembre 2026 | Critère de recette |
| --- | --- | --- |
| 1. Examiner les partitions avant l’entraînement | Le profil local compte les images et les annotations. La revue de diffusion vérifie les patients du jeu réservé plus tard dans le parcours. | Comparer les manifestes locaux d’entraînement, de validation ou de test. Repérer un pseudonyme commun, compter une personne une seule fois par paire de partitions et signaler les cas sans pseudonyme. Le portail présente uniquement des agrégats. Les profils existants restent lisibles. |
| 2. Guider la saisie selon le traitement | L’atelier présente dans le même formulaire des masques, un jeu local, des paramètres d’architecture et des époques. Le serveur applique des règles différentes selon la tâche. | Passer entre segmentation, comptage, entraînement du compteur et entraînement fédéré. Vérifier les contrôles actifs, corriger une soumission invalide en conservant ses réglages et soumettre aussi avec JavaScript désactivé. |
| 3. Retrouver la configuration après l’entraînement | La fiche JSON-LD d’une validation conserve la décision et les métriques. Pour retrouver les réglages demandés, il fallait consulter la tâche. Le suivi MLflow du compteur omettait les époques. | Retrouver les époques locales configurées pour un entraînement et l’architecture pour la segmentation. Vérifier qu’une agrégation est identifiable et que ses données techniques par défaut ne sont pas présentées comme des paramètres d’entraînement. |

### Comparer les patients déclarés dans des manifestes distincts

Les items 19 et 20 de CLAIM 2024 demandent d’expliquer l’affectation des données aux partitions et de préciser à quel niveau elles sont indépendantes. Yagis et ses coauteurs ont comparé une répartition par coupe à une répartition par sujet sur des données de classification d’IRM cérébrales. Ils ont observé une surestimation de la performance lorsque des coupes du même sujet figuraient dans plusieurs partitions. Leur étude motive le contrôle des patients déclarés. Elle ne quantifie aucun effet pour les modèles d’AIMER. [CLAIM, item 19](https://rsna.github.io/claim/item-19.html) · [CLAIM, item 20](https://rsna.github.io/claim/item-20.html) · [Yagis et al., Scientific Reports, 2021](https://pubmed.ncbi.nlm.nih.gov/34799630/)

Le lecteur d’entraînement local utilise les cas de son manifeste. Comparer des fichiers distincts permet de vérifier une répartition choisie par l’équipe sans introduire les images d’évaluation dans ce manifeste. Le contrôle porte sur l’égalité des pseudonymes déclarés, avec la même convention de pseudonymisation pour tous les fichiers. Deux alias différents pour une même personne peuvent masquer un recouvrement. Les identifiants individuels restent sur le poste qui exécute la commande. [Lecteur d’entraînement](../../imaging/workshop_ml/federation.py) · [Guide du profil local](../fr/knowledge.md)

### Corriger un lancement dans l’atelier

Le W3C recommande d’indiquer les entrées attendues et de décrire les erreurs de manière à permettre leur correction. Dans l’atelier, le choix du traitement détermine quelles entrées ont un sens. Un comptage utilise des images ou une source Orthanc configurée. L’entraînement du compteur utilise le nom d’un jeu local. La segmentation sur dépôt demande des images et leurs masques. Le traitement fédéré utilise les données montées sur le nœud de l’établissement. Le formulaire doit refléter ces contrats et le serveur vérifier chaque soumission. [W3C WAI, instructions](https://www.w3.org/WAI/tutorials/forms/instructions/) · [W3C WAI, retour après soumission](https://www.w3.org/WAI/tutorials/forms/notifications/) · [Guide de l’atelier](../fr/workshop.md)

### Relire la configuration d’une exécution

L’item 25 de CLAIM demande de documenter les procédures et hyperparamètres d’entraînement. La fiche de validation peut déjà relier un résultat à sa tâche et à son modèle parent. Le projet peut donc y joindre les réglages enregistrés au lancement et corriger l’omission des époques du compteur dans le suivi MLflow. Une demande de sept époques décrit la configuration. Pour déterminer combien d’époques se sont achevées, il faut consulter des observations d’exécution. [CLAIM, item 25](https://rsna.github.io/claim/item-25.html) · [Guide des fiches de validation](../fr/model-validation.md)
