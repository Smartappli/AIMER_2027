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

## Appui scientifique

Fong et Vedaldi étudient plusieurs façons de perturber une image et discutent les artefacts induits par la perturbation. Bansal, Agarwal et Nguyen montrent, pour une fenêtre glissante, que le choix de sa taille peut modifier les résultats. Ces travaux motivent le choix explicite du remplissage et de la grille dans AIMER. Le projet utilise des cellules disjointes couvrant l'image. [Fong et Vedaldi, ICCV 2017, § 4](https://openaccess.thecvf.com/content_ICCV_2017/papers/Fong_Interpretable_Explanations_of_ICCV_2017_paper.pdf#page=4) · [Bansal et al., CVPR 2020, § 4.4.1](https://openaccess.thecvf.com/content_CVPR_2020/papers/Bansal_SAM_The_Sensitivity_of_Attribution_Methods_to_Hyperparameters_CVPR_2020_paper.pdf#page=8)

L'item 31 de CLAIM 2024 demande de décrire la méthode d'explicabilité, ses paramètres et sa validation dans l'étude. Adebayo et ses collègues proposent de tester si les cartes dépendent des paramètres appris. Les témoins analytiques d'AIMER vérifient le calcul sur des modèles au comportement connu. La localisation d'une lésion et l'utilité clinique demandent une évaluation indépendante sur les populations et les usages concernés. [CLAIM 2024, item 31](https://pmc.ncbi.nlm.nih.gov/articles/PMC11304031/) · [Adebayo et al., NeurIPS 2018](https://proceedings.neurips.cc/paper/2018/hash/294a8ed24b1ad22ec2e7efea049b8737-Abstract.html)
