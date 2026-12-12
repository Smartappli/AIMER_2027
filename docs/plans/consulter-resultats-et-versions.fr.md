# Retrouver un résultat et comprendre son historique

Quatre situations observées sur la base de développement `175c536` orientent ce plan. Chaque étape a un scénario de recette reproductible et peut être livrée séparément.

| Priorité | Situation de départ | Changement et critère de recette |
| --- | --- | --- |
| 1. Comprendre une quarantaine | Trois sites peuvent signaler une dégradation sur leur jeu de contrôle et bloquer la diffusion alors que leurs listes de motifs individuels sont vides. | Montrer les avertissements pris en compte et le quorum dans l’historique et la fiche exportée. Vérifier aussi le cas d’un seul avertissement et celui d’un veto individuel. |
| 2. Retrouver un traitement | La file de l’atelier s’arrête aux 50 traitements récents. | Depuis l’atelier, retrouver par identifiant un traitement plus ancien, ou parcourir les résultats par tâche et état. Vérifier les accès depuis un autre espace et avec un compte membre. |
| 3. Relire un tour fédéré | La fiche d’un site pointe sur son traitement du tour en cours. | Après le passage au tour suivant, identifier les contributions et l’agrégation du tour précédent. Vérifier les informations affichées à chaque participant. |
| 4. Situer un PDF cité | Une ancienne notice reste joignable par son lien, même après l’ajout d’une édition ultérieure. | Depuis la notice citée, identifier son édition et naviguer vers les autres éditions accessibles. Tester une édition retirée et une série portant le même identifiant dans une autre base. |

## Choix et références

1. Le NIST propose de documenter et d’expliquer les résultats d’évaluation dans leur contexte. Pour AIMER, l’explication doit reprendre les signaux réellement utilisés par le calcul de diffusion. Le seuil de décision relève du projet. [NIST AI RMF Playbook, fonction Measure](https://airc.nist.gov/airmf-resources/playbook/measure/)
2. MLflow permet de rechercher des exécutions par leurs attributs, notamment l’identifiant et l’état. Le portail dispose déjà de ces informations dans PostgreSQL. Une recherche locale et des liens de pagination permettent au propriétaire de retrouver un résultat sans serveur de suivi supplémentaire. [MLflow, Search Runs](https://mlflow.org/docs/latest/ml/search/search-runs/) · [GOV.UK Design System, Pagination](https://design-system.service.gov.uk/components/pagination/)
3. McMahan et ses coauteurs décrivent l’agrégation itérative de mises à jour calculées localement. Le modèle de provenance du W3C distingue les activités et les entités qu’elles utilisent ou produisent. Ces deux références motivent la présentation par tour, avec des entrées distinctes pour le calcul local et l’agrégation. [McMahan et al., AISTATS 2017](https://proceedings.mlr.press/v54/mcmahan17a.html) · [W3C, PROV-DM](https://www.w3.org/TR/prov-dm/#core-structures)
4. Les bonnes pratiques 7 et 8 du W3C recommandent un indicateur de version et un historique. Dans une base institutionnelle, les liens d’historique doivent respecter les mêmes droits que la consultation directe de chaque notice. [W3C, indicateur de version](https://www.w3.org/TR/dwbp/#VersioningInfo) · [W3C, historique des versions](https://www.w3.org/TR/dwbp/#VersionHistory)

## Utilisation de l’archive sur petit écran

L’identifiant complet reste lisible et copiable dans le tableau. Sur un écran étroit, le propriétaire peut atteindre le tableau avec la touche Tab et le faire défiler horizontalement. Les filtres et la pagination gardent la largeur de la page. Le test Chrome exerce le formulaire en français avec JavaScript désactivé et contrôle la largeur du document à 320 pixels CSS. Le W3C illustre ce traitement des tableaux dans son explication du critère de redistribution du contenu. [WCAG 2.2, comprendre le critère 1.4.10](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html)

## Actualisation du suivi d’une étude

Quand une agrégation échoue, l’historique propose un formulaire de reprise. Django génère un nouveau masque pour le jeton CSRF à chaque rendu, y compris lorsque l’étude n’a pas évolué. Le portail actualise le jeton du formulaire sans remplacer le tableau pour ce seul changement. Le lecteur garde ainsi sa sélection de texte et sa position de défilement. Un changement de statut ou de contribution déclenche toujours la mise à jour du tableau. [Django, fonctionnement de la protection CSRF](https://docs.djangoproject.com/en/6.1/ref/csrf/#how-it-works)

## Reproduire les vérifications

| Parcours | Situation vérifiée | Test du dépôt |
| --- | --- | --- |
| Décision de diffusion | Trois votes pour la même règle bloquent le téléchargement. Le nombre de votes et le seuil restent consultables dans la fiche. | [Tests de diffusion](../../website/test_release.py) |
| Archive | Parmi 52 traitements datés à l’identique, la deuxième page conserve les filtres et l’ordre. Le propriétaire retrouve aussi le dernier par UUID. | [Tests de l’archive](../../website/test_job_archive.py) et [parcours Chrome](../../tools/browser_queue.py) |
| Étude fédérée | Le passage au tour suivant conserve les contributions du tour précédent. Les liens vers les fiches respectent l’établissement propriétaire. | [Tests des études](../../website/test_studies.py) |
| Actualisation du suivi | Après un échec, le tableau et le focus sur le bouton de reprise sont conservés au renouvellement du jeton. Quand l’agrégation repasse en attente, son statut change et le bouton disparaît. | [Parcours Chrome](../../tools/browser_queue.py) |
| Notice PDF | Une révision conserve le lien vers la page citée. Une édition retirée et une série identique dans une autre base restent exclues de l’historique. | [Tests des bases documentaires](../../website/test_workspace_knowledge.py) |
