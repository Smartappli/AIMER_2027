# Documentation de l’atelier d’imagerie

[English](../README.md) · **Français** · [Nederlands](../nl/README.md) · [Deutsch](../de/README.md)

**Vous découvrez l’atelier ?** La [première visite](first-visit.md) explique ce qu’est un masque et comment interpréter un comptage. La [visite en images](index.html) montre ce que voient le propriétaire et les membres d’un espace.

[Essayez 32 travaux pratiques dans votre navigateur](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/swap). Saurez-vous repérer un chiffre manuscrit inversé en miroir dans le jeu de test ? Quel est le plus petit chevauchement qui permet de garder le centre lumineux d’une galaxie dans une seule tuile ? Saurez-vous retrouver le manchot sans écrire son nom ?

Commencez par le TP de votre choix et téléchargez un seul carnet Markdown pour tous les TP validés. Ouvrez `docs/drift-lab.html` pour travailler hors ligne. Sans JavaScript, choisissez un guide et dépliez les corrigés au fil des exercices. [Guide des TP 1 à 8](drift-lab.md) · [Guide des TP 9 à 16](more-labs.md) · [Guide des TP 17 à 24](advanced-labs.md) · [Guide des TP 25 à 32](audit-labs.md)

## Travailler avec les images et les modèles

- [Audit WCAG 2.2 du portail](../plans/audit-wcag-22.fr.md). Retrouvez les écarts reproduits, les corrections et les conditions de vérification.

- [Accéder au contenu, corriger une saisie et suivre un traitement](../plans/navigation-et-suivi-des-traitements.fr.md). Consultez le plan, les critères de recette et les références W3C.
- [Dessiner un masque, segmenter une zone et compter des objets](image-annotation.md). Essayez l’éditeur sur trois disques fictifs avant d’ouvrir votre propre image.
- [Préparer les images, entraîner et suivre un traitement](workshop.md). Découvrez les formats acceptés, les droits du propriétaire et la file d’attente.
- [S’exercer et évaluer un modèle](model-validation.md). Examinez les explications, les motifs de quarantaine et les preuves exigées pour la diffusion.
- [Choisir un avatar 3D](scientific-avatars.md). Comparez les sept personnages, la lecture locale et l’option texte seul.

## Préparer une étude

- [Quatre décisions à rendre vérifiables](../plans/decisions-atelier.fr.md). Du contrôle des partitions à la relecture des citations, retrouvez les priorités, les épreuves prévues et leurs fondements scientifiques.

- [État des connaissances et priorités de l’atelier](../plans/validation-scientifique.fr.md). Suivez un cas de la préparation des données à l’interprétation du résultat.

- [Vérifier le profil des images avant la recherche](../plans/profil-entree-catalogue.fr.md). Retrouvez le parcours d’import et d’interprétation du profil agrégé, ses références et ses critères de recette.
- [Retrouver, citer et retirer une source privée](../plans/parcours-sources-privees.fr.md). Parcourez les priorités, les décisions techniques et les critères de vérification des bases documentaires.
- [Consulter un compte rendu et réutiliser les résultats d’un vote](../plans/consulter-et-reutiliser-les-resultats.fr.md). Retrouvez les critères de vérification de la navigation, de la date des décisions et des moyennes exportées.
- [Détecter et contenir un risque d’empoisonnement](../plans/detection-et-mitigation-empoisonnement.fr.md). Suivez les contrôles d’intégrité, la qualité du jeu de validation, les quarantaines et l’interprétation des mesures.
- [Vérifier une recherche et retrouver une évaluation](../plans/recherche-bibliographique-et-evaluations.fr.md). Suivez les critères de vérification des requêtes publiques, de la sélection des références et des résultats de vote.
- [Retrouver un résultat et comprendre son historique](../plans/consulter-resultats-et-versions.fr.md). Consultez les priorités et les critères de vérification des traitements, décisions de diffusion, tours fédérés et éditions de PDF.
- [Relire les annotations d’images](../plans/relecture-annotations.fr.md). Retrouvez les critères de contrôle des contours, des cadres et de l’accord entre masques.
- [Parcours de modélisation](../plans/parcours-modelisation.fr.md). Vérifiez la séparation des patients et les entrées attendues pour lancer un traitement.
- [Plan fonctionnel du catalogue et de l’éditeur](../plans/parcours-fonctionnels.fr.md). Retrouvez les critères de comparaison des résultats publiés et de reprise des annotations.
- [Trouver un modèle dans la littérature](knowledge.md). Vérifiez citations, populations étudiées, bases privées et comparaisons à l’aveugle.
- [Lire les tableaux et les pages numérisées](pdf-extraction.md). Retrouvez la page, la ligne et la colonne d’une mesure publiée.
- [Entraîner entre établissements](federation.md) et [comprendre la moyenne chiffrée](secure-aggregation.md). Déterminez qui peut lire les contributions individuelles.
- [Comparer les performances dans le temps](benchmark.md). Suivez les résultats de classification, de comptage, de segmentation et de localisation, ainsi que ceux de la recherche documentaire et de la détection d’empoisonnement.
- [Utiliser Orthanc](orthanc.md). Raccordez une source locale d’images médicales autorisée.

## Installer et exploiter le service

- [Protéger les réponses HTTP et les diagnostics](../plans/confidentialite-http-et-diagnostics.fr.md). Consultez les choix et les vérifications pour le proxy, le cache, le navigateur et les rapports d’erreur.
- [Choisir un mode d’installation](hospital-installation.md). Créez un portail autonome ou raccordez un nœud de calcul.
- [Comprendre l’architecture](architecture.md) et [exploiter les services](exploitation.md). Suivez le trajet d’une image ou d’une question bibliographique sur les schémas.
- [Protéger les dossiers médicaux et les clés](medical-records.md). Enregistrez les clés, testez la restauration et planifiez leur rotation.
- [Suivre les expériences et les ressources](observabilite.md). Consultez les expériences MLflow, les traces Langfuse et les mesures de consommation.
- Consultez l’[audit de sécurité](security-review.md), les [obligations de gouvernance](governance.md) et l’[état des vérifications](verification.md) avant d’introduire les données de l’établissement.

- Le guide des [plateformes natives et contrôles de PR](native-platforms.md) détaille les sept runners, les navigateurs, les tests d’imagerie et les commandes de reproduction.
