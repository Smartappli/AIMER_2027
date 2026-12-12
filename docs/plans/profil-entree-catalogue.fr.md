# Vérifier un profil d’images avant de lancer une recherche

Au commit `3e30f25`, le portail accepte les profils agrégés v1 et v2 produits par l’outil local. Il sait déjà en afficher les chiffres si le service de recommandation est indisponible. En revanche, la soumission d’un profil valide déclenche une recherche, une erreur de fichier réinitialise les critères et un seul avertissement sur la préparation des images peut apparaître.

| Étape | Changement | Critère de recette |
| --- | --- | --- |
| 1. Corriger l’import | Donner la limite et les versions acceptées près du champ. En cas de refus, indiquer comment corriger le fichier et conserver les choix structurés valides. | Distinguer une taille excessive, un contenu invalide et des fichiers multiples. Le champ en erreur reçoit le focus. Aucune recherche ne démarre. |
| 2. Vérifier avant de rechercher | Ajouter une action de vérification sur le portail de l’établissement. | Avec un profil valide, afficher le bilan sans appel au service de recommandation ni à la recherche documentaire privée. Sans fichier, ramener l’utilisateur au sélecteur. La recherche ordinaire reste accessible. |
| 3. Lire toutes les limites du lot | Afficher la couverture de l’annotation attendue pour l’objectif choisi et les limites cumulées. Préciser sur quelles images portent les chiffres. | Pour trois images de formats différents, avec deux masques dont un mal aligné, rendre les trois constats. Vérifier séparément le comptage et la classification. Le service de recommandation reçoit ses catégories existantes. |
| 4. Essayer avec un fichier fictif | Donner accès à un petit profil v2 téléchargeable dans le formulaire. | Depuis le portail français, télécharger le fichier et le vérifier sans JavaScript. Lire la couverture des masques et constater qu’une comparaison entre partitions est impossible quand les pseudonymes manquent. |

## Choix techniques et références vérifiées

- **Aider à la correction.** Le W3C WAI recommande d’expliquer les contraintes de saisie et de proposer une correction connue près du contrôle concerné. Dans AIMER, la taille et la version du fichier donnent une indication concrète. Les valeurs libres d’un envoi refusé peuvent contenir du texte privé. [W3C, instructions de formulaire](https://www.w3.org/WAI/tutorials/forms/instructions/) · [W3C, suggestions en cas d’erreur](https://www.w3.org/WAI/WCAG22/Understanding/error-suggestion.html)
- **Séparer les deux actions.** Le calcul des indicateurs utilise déjà le résumé agrégé et l’objectif de recherche. Le portail peut donc le réaliser sans interroger un autre service. C’est une application du principe de minimisation au parcours de vérification. Le fichier est envoyé au portail de l’établissement pour ce calcul. [W3C, principes de confidentialité, section 2.2](https://www.w3.org/TR/privacy-principles/#data-minimization)
- **Rendre les limites lisibles.** La section sur la composition de *Datasheets for Datasets* propose de documenter les annotations et les informations manquantes. CLAIM 2024 demande de décrire le traitement des données manquantes. AIMER affiche donc le nombre d’images possédant le type d’annotation attendu, le nombre total examiné et les autres constats disponibles. Ces comptages décrivent la présence d’annotations. L’exactitude des contours demanderait une évaluation distincte. [Gebru et al., *Datasheets for Datasets*](https://arxiv.org/abs/1803.09010) · [RSNA, CLAIM 2024, item 12](https://rsna.github.io/claim/item-12.html)
- **Fournir un exemple utilisable.** Le W3C cite les exemples de formats attendus parmi les aides à la saisie. Le fichier de démonstration suit le schéma versionné de l’outil local et passe par le même import qu’un profil de l’établissement. Ses nombres sont fictifs. [W3C, libellés et instructions](https://www.w3.org/WAI/WCAG22/Understanding/labels-or-instructions.html)

## Reprendre la recherche après la vérification

La recette a révélé un cas supplémentaire. Si une base privée reste sélectionnée, il faut ressaisir sa question avant de lancer une recherche. Le portail explique donc, avant la vérification, que l’action conserve les choix structurés et efface les champs de texte. Après l’affichage du bilan, il indique comment soumettre le fichier et la question. Le test d’intégration vérifie les deux opérations successives et le contenu du message envoyé au service de recommandation.

## Vérifications du 12 décembre 2026

Les 169 tests Django ont réussi sur PostgreSQL 19, ainsi que les quatre tests d’imagerie du module `test_input_profile` et les trois tests navigateur. Dans Chrome en français, JavaScript désactivé, la vérification sans fichier a ramené le focus sur le champ avec son message de correction. La réimportation du fichier fictif téléchargé a ensuite affiché **1 / 2** pour les masques et **Indisponible** pour la comparaison entre entraînement et validation. Les fichiers de traduction compilés contiennent les douze nouveaux libellés dans chacune des quatre langues.
