# Vérifier une recherche bibliographique et retrouver une évaluation

L’examen du portail à la révision `a17e689` a mis en évidence quatre difficultés. Le tableau décrit les changements retenus et les critères qui permettent de les vérifier.

| Étape | Difficulté observée | Critère de recette |
| --- | --- | --- |
| 1. Garder la stratégie par source | Après une recherche précise vide, l’adaptateur peut élargir les termes. Sa seconde réponse remplace la première. | Retrouver dans leur ordre la recherche précise et l’élargissement, leurs expressions, les contraintes appliquées et leurs issues. Une question privée ne doit jamais apparaître dans ces informations. |
| 2. Interpréter la sélection | Le portail affiche « Aucune publication trouvée » pour une sélection vide. Les adaptateurs limitent la réponse à quatre notices par demande et peuvent écarter des entrées inutilisables. | Distinguer une sélection vide, une source occupée, une source indisponible et une recherche restée locale. Lire le nombre de notices retenues et la limite applicable sans les confondre avec le total de la base. |
| 3. Réutiliser les références affichées | Les liens permettent de lire les publications. Récupérer les références d’une source pour une bibliographie demande de les recopier. | Télécharger la sélection publique d’une source depuis la réponse affichée, même sans JavaScript. Conserver les identifiants, la précision des dates et les rétractations signalées. |
| 4. Retrouver les résultats d’une évaluation | La liste continue d’indiquer qu’un vote a été soumis après le troisième vote. Pour découvrir qu’un résultat est disponible, il faut ouvrir le bulletin. | Distinguer les évaluations à noter, en attente des autres votes et terminées. Filtrer par état et objectif tout en préservant l’anonymat des méthodes avant la clôture. |

## Choix techniques et références vérifiées

1. PRISMA-S recommande de décrire les stratégies et limites de recherche par source. AIMER applique ce principe à ses appels aux adaptateurs. Une réponse peut provenir du cache. Les tentatives observées ne fournissent donc pas une date de consultation du fournisseur. [Rethlefsen et al., PRISMA-S, 2021, items 8 et 9](https://doi.org/10.1186/s13643-020-01542-z)
2. L’API arXiv distingue le total des correspondances et les entrées de la page retournée. Le portail connaît la taille de sa sélection après validation des notices. Il peut l’expliquer sans déduire le volume de la littérature disponible. [Manuel de l’API arXiv, format de réponse](https://info.arxiv.org/help/api/user-manual.html)
3. Le format CSL-JSON représente les références sous forme de champs structurés et autorise des dates partielles. Zotero le répertorie parmi ses formats d’import. Un fichier par source conserve la provenance de la sélection. [Schéma d’entrée CSL-JSON](https://github.com/citation-style-language/schema/blob/master/schemas/input/csl-data.json) · [Formats importés par Zotero](https://www.zotero.org/support/kb/importing_standardized_formats)
4. Rendre visible l’état du système aide l’utilisateur à déterminer quelle action est possible. Dans le portail, l’état affiché doit reprendre la règle existante d’ouverture des résultats et les droits de l’établissement. [Harley, Visibility of System Status, Nielsen Norman Group](https://www.nngroup.com/articles/visibility-system-status/)
