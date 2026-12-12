# Que peut-on conclure d’un résultat de l’atelier ?

Une équipe obtient un meilleur Dice sur son jeu de test. Avant de retenir le nouveau modèle, elle doit pouvoir vérifier si des images ont déjà servi à l’entraînement, quels patients contribuent au gain et ce que le modèle prédit quand la structure recherchée est absente. Ces questions guident les premières modifications.

## Périmètre et méthode

La revue porte sur [l’atelier après la fusion de la PR 113](https://github.com/Smartappli/AIMER_2027/tree/239fc4618708eb5f4c344a59b30be2d3dcdb6cea). Le 12 décembre 2026, nous avons consulté des articles originaux, des travaux méthodologiques et des recommandations dans PubMed, PubMed Central et les publications des éditeurs et des conférences. Les recherches ont porté notamment sur *OCT data leakage*, *hierarchical aggregation segmentation*, *patient-clustered bootstrap*, *medical imaging confidence intervals*, *federated learning healthcare*, *citation evaluation* et *saliency sanity checks*. Les liens ci-dessous permettent de vérifier chaque titre et la portée de son utilisation.

Cette sélection ciblée ne constitue pas une revue systématique. Nous avons retenu des questions pour lesquelles le dépôt offre une observation vérifiable et un moyen d’éprouver une modification. Une recommandation de compte rendu aide à choisir ce qu’il faut montrer. Elle ne démontre ni l’efficacité clinique du logiciel ni la valeur d’un seuil de diffusion.

## Quatre livraisons vérifiables sur des données fictives

| Ordre | Observation au départ | Modification et critère de recette |
| --- | --- | --- |
| 1. Retrouver la preuve | Les quatre guides annoncent sept fiches. Le [registre](../../imaging/evidence/study-cards.json) en contient huit. Le badge de couverture annonce 90 % alors que les [deux](../../pyproject.toml) [configurations](../../imaging/pyproject.toml) fixent 85 %. | Rétablir les chiffres, faire contrôler les trois décomptes du registre dans les quatre langues et vérifier qu’un écart est signalé. |
| 2. Séparer les données | Le [profil local](../../imaging/workshop_ml/input_profile.py) compare les pseudonymes. La [revue de diffusion](../../imaging/workshop_ml/validation.py) examine aussi des empreintes de fichiers, plus tard et sur les données qui lui sont soumises. | Rendre la comparaison des fichiers disponible avant la modélisation. Une copie renommée sous un autre pseudonyme doit être signalée une fois. Le portail ne reçoit que des effectifs agrégés. |
| 3. Comparer les segmentations | La fonction `segmentation_scores` cumule les pixels des tuiles d’un appareil. La [comparaison de deux annotations](relecture-annotations.fr.md) porte sur une image. Aucune de ces deux vues ne donne la variation entre deux modèles à poids égal par patient. | Ajouter une analyse locale appariée de masques déjà produits. Séparer les références vides, afficher les dénominateurs et quantifier l’incertitude de l’écart. Conserver la politique de diffusion en vigueur. |
| 4. Lire un résultat de comptage | Dans [le premier exercice](../../website/learning.py), au seuil de 50 %, une erreur par excès compense une omission. Le total seul peut induire en erreur. | Montrer les objets correctement repérés, la précision et le rappel avec leurs dénominateurs. Vérifier le cas de compensation et les quatre langues. |

L’ordre tient compte de ce qu’une équipe peut vérifier seule avant de comparer des modèles. L’atelier doit d’abord décrire correctement ses sources, puis permettre de repérer une contamination des partitions. L’interprétation des écarts vient ensuite.

## Ce que les articles changent dans les choix techniques

**Séparation et annotations.** [Tejani et coll., CLAIM 2024, *Radiology: Artificial Intelligence*](https://pmc.ncbi.nlm.nih.gov/articles/PMC11304031/) demandent de décrire la référence, les lecteurs et les désaccords (items 15 à 18), puis le découpage et son niveau d’indépendance (19 et 20). [Tampu et coll., *Scientific Data*, 2022](https://doi.org/10.1038/s41597-022-01618-6) montrent en classification d’images OCT comment le découpage peut fausser l’évaluation. Cela motive deux contrôles distincts, sur les personnes déclarées et sur les copies de fichiers. L’ampleur du biais observé en OCT ne se transpose pas à l’atelier.

**Mesure et incertitude.** [Maier-Hein et coll., *Metrics Reloaded*, 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11182665/) expliquent les conséquences d’un nombre variable d’images par patient. [Reinke et coll., *Nature Methods*, 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11181963/) décrivent les difficultés que posent les références et prédictions vides. Ces travaux justifient d’expliciter l’unité de calcul et de réserver une mesure aux cas négatifs. [Rutter, *Academic Radiology*, 2000](https://pubmed.ncbi.nlm.nih.gov/10845400/) étudie le rééchantillonnage de données corrélées par patient pour des mesures diagnostiques. Son travail motive l’unité de rééchantillonnage, sans valider à lui seul un intervalle sur le Dice. [André et coll., *Medical Image Analysis*, 2026](https://pubmed.ncbi.nlm.nih.gov/42887473/) montrent que la fiabilité des intervalles dépend entre autres de la métrique, de l’agrégation et de l’effectif. L’atelier ne déduit donc pas de taille minimale universelle de cette étude.

**Recherche et explications.** [Gao et coll., EMNLP 2023](https://aclanthology.org/2023.emnlp-main.398/) distinguent la qualité des citations de celle du texte généré. La présence d’un lien ne garantit pas que la source soutient l’affirmation. [Adebayo et coll., NeurIPS 2018](https://proceedings.neurips.cc/paper/2018/hash/294a8ed24b1ad22ec2e7efea049b8737-Abstract.html) interrogent la sensibilité des cartes de saillance aux paramètres du modèle. La plausibilité visuelle d’une carte d’occlusion ne suffit pas à démontrer sa fidélité.

**Validation entre établissements.** [Zhang et coll., *Patterns*, 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11240178/) décrivent les différences de populations, de prévalence et d’effectifs entre sites. Une moyenne fédérée des poids ne répond pas à la question de la performance dans chaque établissement. Le consensus [FUTURE-AI, *BMJ*, 2025](https://www.bmj.com/content/388/bmj-2024-081554) relie notamment traçabilité, robustesse et utilisabilité. Nous en retenons l’intérêt de documenter les conditions de l’essai et les erreurs que l’utilisateur peut observer.

## Vérifications du registre et des partitions

La commande `uv run --locked python tools/check_documentation.py` recompte les fiches, les couples bibliothèque–modèle et les publications représentées. Chaque guide de vérification affiche ces trois nombres en gras sur la ligne qui renvoie au registre. L’essai qui simule sept fiches au lieu de huit signale les quatre langues. Le test vérifie la cohérence des décomptes. La fidélité du passage à l’article relève de la relecture.

Pour le second contrôle, depuis `imaging/`, une équipe peut exécuter la commande suivante sur ses manifestes locaux.

```sh
uv run --locked python -m workshop_ml.input_profile train/manifest.json --test-manifest test/manifest.json --compare-files > input-profile.json
```

Le choix de SHA-256 reprend la convention du contrôle de diffusion. Il permet une lecture en flux, y compris pour de grandes lames. L’option reste explicite car la lecture de tous les octets a un coût. Les formats précédents restent utilisables. Le [test du profil](../../imaging/tests/test_input_profile.py) répète la même image sous deux noms et des pseudonymes différents. L’intersection contient un seul contenu et aucun pseudonyme. Le [test du portail](../../website/test_imaging.py) vérifie que le signal persiste même en l’absence de pseudonymes et que les effectifs restent hors de la requête de recherche.

Une équipe qui trouve une copie peut reprendre localement les manifestes, contrôler l’origine des images et refaire la répartition avant de figer le jeu de test. L’outil ne reconnaît pas deux encodages différents d’un même cliché, deux coupes voisines ni deux images issues de la même vidéo. L’absence de copie ne prouve donc pas l’indépendance. [Profil détaillé](../fr/knowledge.md)

## Lire la comparaison appariée

L’[outil local](../../imaging/workshop_ml/paired_masks.py) prend les deux prédictions dans la même entrée que l’image et son annotation. Il n’entraîne aucun modèle. Avant de produire les masques, consignez les versions des deux modèles, le prétraitement, les seuils choisis sur les données de développement et la règle d’inclusion. Gardez cette trace et le manifeste dans l’établissement. [Format et commande](../fr/model-validation.md)

Le programme refuse un pseudonyme vide, une image répétée à l’octet près, la réutilisation du fichier de référence comme prédiction et des grilles incompatibles. Il vérifie les dimensions et, lorsqu’elle est fournie par le lecteur, la transformation affine. Ce contrôle ne peut établir à lui seul la correspondance anatomique des images. Une prédiction associée au mauvais examen de même taille peut lui échapper. L’équipe doit contrôler l’appariement.

Pour une référence non vide, le Dice d’un cas est le double du nombre de pixels communs divisé par la somme des deux surfaces. Les tuiles sans recouvrement et les coupes d’un volume participent au même calcul. Pour une référence vide, l’indicateur vaut un si la prédiction contient au moins un pixel positif, zéro sinon. Cette convention sensible au moindre pixel décrit la présence d’une erreur dans un cas. Elle ne mesure pas un nombre d’événements par minute.

Dans chaque groupe, le programme calcule la moyenne des cas d’une personne, puis la moyenne entre personnes. Un même patient peut contribuer aux deux groupes. Le rapport donne donc les deux effectifs et le nombre total de patients distincts. Un groupe vide ne reçoit aucun score. Cette lecture complète le Dice calculé sur l’ensemble des pixels par appareil lors de la revue de diffusion. Les deux valeurs peuvent diverger.

L’écart s’obtient en soustrayant, patient par patient, la moyenne du modèle initial à celle du candidat. Pour rendre l’essai reproductible, le programme trie ces différences, tire avec remise autant de différences que de patients et conserve la moyenne de chaque tirage. Les 2 000 tirages, la graine 2027 et les quantiles linéaires à 2,5 et 97,5 % sont des choix d’implémentation. Le rapport précise la version de NumPy. Le rééchantillonnage conserve les paires et suppose des patients indépendants au sein du site. Il ignore la variabilité liée au réentraînement et au choix de l’établissement.

Avec moins de deux patients ou des écarts tous identiques, le rapport donne la raison de l’absence d’intervalle. Dans les autres cas, l’intervalle à 95 % reste exploratoire. Son niveau nominal ne garantit pas sa couverture effective. Les [tests synthétiques](../../imaging/tests/test_paired_masks.py) contrôlent le calcul, le changement d’ordre des observations et les cas limites. Ils ne valident pas la couverture statistique. Les travaux de Rutter et d’André cités plus haut motivent ces précautions.

## Comprendre le comptage dans l’exercice

Dans la partie consacrée à la détection d’objets, [Maier-Hein et coll.](https://pmc.ncbi.nlm.nih.gov/articles/PMC11182665/) recommandent de définir la localisation et l’appariement avant de choisir les mesures. Dans la [grille de l’exercice](../../website/templates/website/demo.html), chaque case contient au plus un objet et une détection. Une détection est correcte si le cadre entoure un cercle. Cette règle suffit ici. Un détecteur produisant plusieurs boîtes autour d’un même objet demanderait une règle d’attribution distincte.

Au seuil de 50 %, on compte quatre cadres et quatre cercles. Un cadre entoure pourtant la croix, et le cercle dont le score est de 36 % reste sans cadre. La précision et le rappel valent tous deux 3/4. À 60 %, la croix perd son cadre. La précision passe à 3/3 et le rappel reste à 3/4. Les deux dénominateurs rendent ce changement visible.

La [vérification du calcul](../../website/test_release.py) couvre les quatre seuils, les quatre langues et les dénominateurs nuls. Le [parcours dans Chrome](../../tools/browser_queue.py) permet de contrôler l’ouverture au clavier et la lecture sur un écran étroit. Les seuils de la grille sont des exemples pédagogiques. Ils ne servent pas à choisir le seuil d’un modèle de recherche.

Sur un écran de 320 pixels CSS, la largeur minimale des huit colonnes et les marges intérieures pouvaient repousser le bord de la grille hors de la page. La [feuille de style](../../website/static/website/portal.css) conserve les huit positions et place le symbole au-dessus du score sur petit écran. Le test vérifie que la grille tient dans son panneau et que les cellules restent lisibles sans débordement horizontal. Le [critère 1.4.10 des WCAG 2.2](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html) motive le choix de la largeur de test. Il prévoit une exception pour les éléments dont le sens exige deux dimensions. Dans cet exercice, on peut préserver les positions sans imposer de défilement horizontal. Cette vérification ciblée ne suffit pas à établir la conformité du portail.

## Étapes à évaluer avec les équipes concernées

| Domaine et point d’appui | Prochaine épreuve | Décision attendue |
| --- | --- | --- |
| [Annotation](relecture-annotations.fr.md) | Faire relire un lot défini à l’avance par deux lecteurs indépendants. Distinguer contours divergents et désaccord sur la présence de la cible. | Documenter les compétences, les consignes, le mode d’arbitrage et le nombre de cas exclus avant de retenir la référence. |
| [Recherche documentaire](garde-fous-synthese.fr.md) | Sur des questions publiques figées, faire coter à l’aveugle le soutien de chaque affirmation par le passage cité et relever les affirmations sans preuve. | Rapporter séparément les citations justifiées et les affirmations couvertes, avec les désaccords des lecteurs. |
| [Explication par occlusion](explicabilite-occlusion.fr.md) | À entrée, cible et découpage constants, comparer la carte du modèle à celle obtenue après réinitialisation de couches. | Documenter la sensibilité à la référence et aux poids avant toute étude de l’utilité pour le lecteur. |
| [Fédération](../fr/federation.md), [agrégation chiffrée](agregation-homomorphe.fr.md) et [quarantaine](detection-et-mitigation-empoisonnement.fr.md) | Figer les versions des modèles et la politique. Comparer sur chaque site l’évolution des erreurs et des mises en quarantaine avec et sans incident simulé. | Rapporter les écarts par site, les refus et les résultats manquants. Une somme exacte ne garantit pas la qualité des contributions. |
| [Traçabilité des versions](consulter-resultats-et-versions.fr.md) et [exploitation](../fr/exploitation.md) | Rejouer une décision de diffusion à partir de la fiche du modèle et du journal local. Faire retrouver l’origine d’une erreur par un utilisateur d’un autre site sur des cas fictifs. | Relever les informations manquantes et les accès refusés. Conserver les données détaillées et les petites cellules au sein du site. |

Ces épreuves sont des propositions. Les tests logiciels sur des exemples fabriqués ne permettent pas de conclure à l’accord entre lecteurs, à la généralisation clinique ou à l’utilité en établissement.
