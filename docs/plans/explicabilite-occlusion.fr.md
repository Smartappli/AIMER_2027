# Explicabilité par occlusion en imagerie

## Ce que mesure le projet

L'audit du commit `03bdc8a` porte sur deux parcours. En segmentation, la commande locale mesure la probabilité moyenne du premier plan dans l'annotation. En classification, le benchmark suit la probabilité de la classe prédite sur le champ synthétique initial. Dans les deux cas, le logiciel remplace une cellule, repasse l'image dans le modèle et soustrait le nouveau score au score original. Une valeur négative signifie que le score augmente après remplacement.

## Plan d'action et critères de vérification

| Écart observé | Changement retenu | Vérification prévue |
| --- | --- | --- |
| Les deux commandes utilisent quatre cellules par axe et la moyenne de chaque canal. Le rapport donne les rectangles, sans les valeurs de remplacement. | Permettre le choix de la grille et du remplissage. Enregistrer leurs valeurs avec la définition du signe. | Comparer les résultats à un calcul connu, y compris sur une image non carrée. Un modèle à score constant doit donner des variations nulles. |
| La segmentation applique la sigmoïde avant de vérifier que la sortie est finie. Un logit infini peut ainsi donner une probabilité de 0 ou 1. | Contrôler les entrées et les prédictions avant de produire une explication. | Vérifier le rejet du cas non fini, à la prédiction initiale comme après perturbation. |
| En segmentation, le rapport donne la fenêtre source et l'empreinte du modèle. En classification, il donne l'empreinte du jeu d'évaluation constituée avant l'éventuelle réduction du contraste. | Identifier le tenseur effectivement expliqué, rendre la région de calcul vérifiable et préciser ses coordonnées. Conserver les identifiants historiques. | Changer seulement l'annotation, puis seulement le contraste. Vérifier quelles empreintes changent et quelle région sert réellement au calcul. |
| Une seule carte du benchmark ne renseigne pas sur l'effet du choix de remplissage. | Refaire l'explication pour la même prédiction sur le même champ synthétique avec deux remplissages et publier les observations. | Vérifier l'égalité du champ, de la classe et du score original avant de comparer cellule par cellule les variations signées. |

## Vérification du calcul

Les [tests du protocole](../../imaging/tests/test_occlusion_protocol.py) vérifient les deux signes sur un modèle dont la réponse dépend d'un pixel connu. En changeant le pixel lu par le modèle, la cellule influente se déplace sur la même image. Un score constant donne une carte nulle. Un autre témoin produit un logit non fini uniquement après occlusion et vérifie que le calcul s'interrompt. Ces contrôles s'exécutent avec `python -m unittest discover -s tests -p test_occlusion_protocol.py` depuis le répertoire `imaging`.

## Identifier ce qui a été expliqué

L'empreinte `input_tensor.sha256` porte sur le tenseur prétraité présenté au modèle. Le préfixe ASCII du hachage contient le type NumPy, un deux-points, les dimensions séparées par une virgule et un saut de ligne. Suivent les octets contigus en ordre C, en petit-boutiste. En segmentation, le même procédé s'applique au masque binaire en octets 0 ou 1. Le fichier local `roi.png` affiche cette région en noir et blanc. `source_window` donne le plan, l'origine et les dimensions de la fenêtre dans la source. Une fenêtre partielle peut devenir carrée lors du redimensionnement pour le modèle.

En classification, `evaluation_sha256` identifie le jeu source. `model_state_sha256` porte sur les poids et les tampons persistants du classifieur. Pour chaque nom de son `state_dict`, trié par ordre lexicographique, le calcul SHA-256 reçoit la longueur du nom UTF-8 sur quatre octets en grand-boutiste, le nom, puis les 32 octets de l'empreinte du tenseur. Les [tests de provenance](../../imaging/tests/test_explanation_provenance.py) vérifient un vecteur de référence indépendant, deux régions sur la même tuile et deux conditions de contraste. La CI exporte le champ synthétique nº 1 pour l'évaluation standard et pour celle à contraste réduit.

## Résultats sur le champ synthétique nº 1

L'essai porte sur le [code évalué au commit `1b204c8`](https://github.com/Smartappli/AIMER_2027/tree/1b204c8664d22b213c7f1d0780f4fbd38d77a0bb/imaging) avec PyTorch 2.15.0 sur CPU, timm 1.0.32 et un seul thread de calcul. Le protocole utilise 24 champs d'entraînement et 18 champs d'évaluation. Les graines sont 274 pour l'entraînement, 7331 pour l'évaluation et 41 pour l'initialisation du modèle. La classe de référence du champ nº 1 est `cell`.

| Champ | Grille | Remplissage | Classe expliquée | Probabilité avant occlusion |
| --- | --- | --- | --- | ---: |
| Original | 4 × 4 | Moyenne des canaux | `cell` | 0,698683 |
| Original | 4 × 4 | Zéro | `cell` | 0,698683 |
| Original | 2 × 2 | Moyenne des canaux | `cell` | 0,698683 |
| Contraste multiplié par 0,6 autour de 0,5 | 4 × 4 | Moyenne des canaux | `empty` | 0,492420 |

Les quatre essais ont la même empreinte du classifieur, `317485ffae136fe589b2fa7b67f6c79343800cdb91f3f343c4198e9998970007`. L'empreinte du tenseur d'entrée passe de `4180f254983004d94743b507362947d8c2ace93824b62ad85cb6601a0d0ccb8b` à `35f099c5cf244de20bf2ea70e33156ae60dba22cf86b44eb7424aa5df65fd4df` quand le contraste diminue. Cette transformation change aussi la classe expliquée. Comparer directement ces deux cartes mélangerait un changement d'entrée et un changement de cible.

Sur le champ original, chaque cellule ci-dessous donne la variation du score en **points de probabilité**, d'abord avec la moyenne des canaux, puis avec zéro. Les coordonnées sont exprimées en pixels de l'entrée 64 × 64. Les bornes supérieures sont exclues.

| y / x | 0 à 16 | 16 à 32 | 32 à 48 | 48 à 64 |
| --- | ---: | ---: | ---: | ---: |
| 0 à 16 | +2,59 / +2,88 | +1,73 / −1,44 | +2,11 / +2,23 | +0,31 / −0,53 |
| 16 à 32 | −0,62 / +1,22 | −2,04 / −0,44 | **−2,13 / +1,97** | +0,34 / −0,28 |
| 32 à 48 | −1,38 / −0,28 | −0,21 / −2,68 | −2,00 / +1,32 | +0,37 / −0,25 |
| 48 à 64 | +0,03 / −0,06 | +0,08 / −0,12 | +0,04 / −0,14 | +0,18 / −0,23 |

Les 16 variations diffèrent de plus de 0,000001 en probabilité, et 11 changent de signe. L'écart maximal entre remplissages vaut 4,0924 points avant arrondi. Avec la moyenne et une grille 2 × 2, la plus grande variation absolue vaut 5,64 points pour la région de 32 × 32 pixels en haut à gauche. Le réglage initial en 4 × 4 reproduit exactement la probabilité et les 16 variations du même essai au commit `03bdc8a` dans cet environnement. Ces observations décrivent un champ synthétique et un classifieur.

### Comparaison avec un second environnement

La CI du commit `ca2a3a5` a produit les cartes 4 × 4 avec remplissage moyen sur le champ original et le champ à contraste réduit. Les deux archives contiennent les mêmes empreintes d'entrée que les essais locaux. En CI, l'empreinte du classifieur vaut `9f248c1c6c9af14d55c80a30a86ebe676b570f5a68fd4260521151d989fa3904` pour ces deux conditions. Elle diffère de l'empreinte locale. La classe expliquée reste `cell` sur l'original et `empty` sous contraste réduit. Cellule par cellule, l'écart maximal entre un export CI et son équivalent local est de 0,00000011921 en probabilité, sans changement de signe sur ces deux cartes. L'origine de l'écart entre les états entraînés n'a pas été isolée. [Exécution imagerie](https://github.com/Smartappli/AIMER_2027/actions/runs/48942273224) · [Archive du champ original](https://github.com/Smartappli/AIMER_2027/actions/runs/48942273224/artifacts/16603330997) · [Archive à contraste réduit](https://github.com/Smartappli/AIMER_2027/actions/runs/48942273224/artifacts/16602823734)

### Reproduire les quatre essais

Exécuter depuis `imaging`. Dans chaque répertoire de sortie, `class-explanation/explanation.json` contient les valeurs avant arrondi et `field.png` dans le même sous-répertoire montre le champ utilisé.

```sh
uv run --locked python -m benchmarks.vision --repeats 1 --explain-case 1 --explain-grid 4 --explain-baseline mean --output reports/xai/mean4
uv run --locked python -m benchmarks.vision --repeats 1 --explain-case 1 --explain-grid 4 --explain-baseline zero --output reports/xai/zero4
uv run --locked python -m benchmarks.vision --repeats 1 --explain-case 1 --explain-grid 2 --explain-baseline mean --output reports/xai/mean2
uv run --locked python -m benchmarks.vision --repeats 1 --explain-case 1 --explain-grid 4 --explain-baseline mean --low-contrast --output reports/xai/lowmean4
```

## Appui scientifique

Fong et Vedaldi étudient plusieurs façons de perturber une image et discutent les artefacts induits par la perturbation. Bansal, Agarwal et Nguyen montrent, pour une fenêtre glissante, que le choix de sa taille peut modifier les résultats. Ces travaux motivent le choix explicite du remplissage et de la grille dans AIMER. Le projet utilise des cellules disjointes couvrant l'image. [Fong et Vedaldi, ICCV 2017, § 4](https://openaccess.thecvf.com/content_ICCV_2017/papers/Fong_Interpretable_Explanations_of_ICCV_2017_paper.pdf#page=4) · [Bansal et al., CVPR 2020, § 4.4.1](https://openaccess.thecvf.com/content_CVPR_2020/papers/Bansal_SAM_The_Sensitivity_of_Attribution_Methods_to_Hyperparameters_CVPR_2020_paper.pdf#page=8)

L'item 31 de CLAIM 2024 demande de décrire la méthode d'explicabilité, ses paramètres et sa validation dans l'étude. Adebayo et ses collègues proposent de tester si les cartes dépendent des paramètres appris. Les témoins analytiques d'AIMER vérifient le calcul sur des modèles au comportement connu. La localisation d'une lésion et l'utilité clinique demandent une évaluation indépendante sur les populations et les usages concernés. [CLAIM 2024, item 31](https://pmc.ncbi.nlm.nih.gov/articles/PMC11304031/) · [Adebayo et al., NeurIPS 2018](https://proceedings.neurips.cc/paper/2018/hash/294a8ed24b1ad22ec2e7efea049b8737-Abstract.html)
