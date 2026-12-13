# Quatre décisions à rendre vérifiables dans l’atelier

Une équipe veut remplacer son modèle de segmentation. Avant de comparer deux scores, elle a besoin de savoir si les images de test sont indépendantes de l’entraînement. Devant un Dice nul, elle doit pouvoir distinguer une prédiction vide d’une région tracée ailleurs. Il reste à expliquer la décision aux participants et à vérifier ce que les sources citées permettent réellement d’affirmer.

Cette revue ciblée prolonge la [première campagne de validation](validation-scientifique.fr.md). Elle part de la [version publique après la PR 115](https://github.com/Smartappli/AIMER_2027/tree/f7b292e101818b357c21135a40dbb58405d32ec3). Pour chaque décision, nous avons rapproché le code d’un résultat expérimental ou d’une recommandation méthodologique. Les recherches du 13 décembre 2026 ont porté sur la contamination des partitions d’images, l’agrégation des métriques de segmentation, les effets du retour pédagogique et l’évaluation des citations. Les liens renvoient aux articles, à leurs notices ou aux actes de conférence. Il s’agit d’une sélection raisonnée, sans prétention d’exhaustivité.

## Plan de mise en œuvre

| Priorité | Point de départ vérifiable | Critère de recette sur données fictives |
| --- | --- | --- |
| 1. Séparer les données | Le [profil d’entrée](../../imaging/workshop_ml/input_profile.py) compare les pseudonymes et les fichiers entiers. Une modification des métadonnées peut changer l’empreinte du fichier. | Repérer des pixels identiques dans des fichiers distincts. Vérifier qu’un pixel changé suffit à rompre l’égalité et que le profil destiné au portail reste inchangé. |
| 2. Interpréter une erreur | La [comparaison appariée](../../imaging/workshop_ml/paired_masks.py) distingue déjà les références positives et négatives. Deux prédictions de nature différente peuvent avoir le même Dice nul. | Compter les passages entre prédiction vide, région disjointe et recouvrement. Distinguer les effectifs par cas des taux à poids égal par patient. |
| 3. Expliquer une décision | Dans les [exercices](../../website/learning.py), la dernière réponse dépend de la position de deux essais dans une liste. Une erreur donne peu d’indications pour refaire le raisonnement. | Expliquer la différence entre moyenne et perte locale, puis comparer les erreurs sur le même protocole. Vérifier les quatre langues, la reprise et la remise à zéro. |
| 4. Contrôler une synthèse | Le [banc de recherche](../../imaging/benchmarks/retrieval.py) évalue le classement des articles. Le [contrôle des citations](../../imaging/workshop_ml/synthesis_format.py) rattache un fragment à sa source. | Sur des réponses figées, compter séparément les affirmations étayées et les citations utiles selon deux lecteurs. Rendre visibles les désaccords, les cotations manquantes et les réponses absentes. |

L’ordre commence par ce qui peut invalider une comparaison entière. L’analyse des erreurs vient ensuite, puis l’explication des décisions et leur justification documentaire. Les contrôles exploratoires sont locaux. Les seuils de diffusion et les droits des hôpitaux restent inchangés.

## Ce que les articles permettent de décider

### Des partitions qui semblent distinctes

[Abhishek, Jain et Hamarneh, *Scientific Data*, 2025](https://doi.org/10.1038/s41597-025-04382-5) ont retrouvé des images de la même lésion dans plusieurs partitions et des doublons sous des identifiants différents. [Tampu et coll., *Scientific Data*, 2022](https://doi.org/10.1038/s41597-022-01618-6) montrent en OCT que le choix du découpage peut gonfler les performances mesurées. Nous proposons un contrôle reproductible de l’égalité des tableaux décodés. Les deux études motivent la recherche de chevauchements. Elles ne valident pas cet algorithme particulier. Deux prises de vue différentes d’une même lésion peuvent lui échapper. L’équipe doit encore vérifier les groupes de patients et d’examens.

### Le sens d’un zéro

[Maier-Hein et coll., *Metrics Reloaded*, 2024](https://doi.org/10.1038/s41592-023-02151-z) recommandent d’adapter les mesures à la question posée. [Reinke et coll., *Nature Methods*, 2024](https://doi.org/10.1038/s41592-023-02150-0) décrivent les difficultés liées aux masques vides et à l’inégale contribution des patients. La grille à trois états proposée ici répond à une question de relecture locale. Elle conserve le Dice pour quantifier le recouvrement. Un pixel commun ne suffit pas à prouver la qualité d’une localisation. L’[étude d’André et coll., *Medical Image Analysis*, 2026](https://pubmed.ncbi.nlm.nih.gov/42887473/) montre que la fiabilité des intervalles varie notamment avec la métrique, le mode d’agrégation et la taille de l’échantillon. Les intervalles du logiciel restent exploratoires.

### Un raisonnement que le participant peut refaire

[Zech et coll., *PLOS Medicine*, 2018](https://doi.org/10.1371/journal.pmed.1002683) ont observé une généralisation variable d’un hôpital à l’autre en radiographie thoracique. Cela motive la présentation des écarts locaux à côté de la moyenne. Le seuil du quiz reste fictif. La [méta-analyse de Van der Kleij et coll., 2015](https://doi.org/10.3102/0034654314564881) donne une raison de proposer une explication après la réponse. Un [essai randomisé en formation biomédicale, 2019](https://pubmed.ncbi.nlm.nih.gov/30943962/) n’a toutefois pas établi de bénéfice supplémentaire dans son contexte. Pour mesurer un apprentissage dans l’atelier, il faudrait proposer un cas inédit à distance, avec un groupe de comparaison.

### Une référence peut être exacte et mal employée

[Gao et coll., EMNLP 2023](https://aclanthology.org/2023.emnlp-main.398/) distinguent la qualité des citations de l’exactitude des réponses. Le passage cité peut être pertinent pour une méthode tout en laissant sans preuve un gain annoncé. Le contrôle proposé sépare le soutien fourni à toute l’affirmation de la contribution de chaque passage. Les lecteurs doivent pouvoir refuser une extrapolation et signaler un cas non coté. Cette grille humaine est une adaptation locale, distincte du calcul automatique d’ALCE.

## Épreuves suivantes

| Domaine | Épreuve à préparer | Limite à documenter |
| --- | --- | --- |
| Explication par occlusion | Comparer les cartes sur les mêmes images avant et après réinitialisation des poids, à cible et découpage fixes. Consigner aussi les sorties du modèle. | [Adebayo et coll., NeurIPS 2018](https://proceedings.neurips.cc/paper/2018/hash/294a8ed24b1ad22ec2e7efea049b8737-Abstract.html) motivent ce contrôle de sensibilité. Il ne prouve pas l’utilité des cartes pour un lecteur. |
| Étude fédérée | Rejouer chaque décision avec la même politique, les mêmes contributions et les mêmes lots locaux. Comparer les écarts par hôpital et compter les évaluations absentes. | Les [résultats par centre en imagerie fédérée](https://www.nature.com/articles/s41598-026-47631-2) justifient un examen local. Les gains et seuils ne se transposent pas d’une étude à l’autre. |
| Usage réel | Soumettre des cas inédits à deux lecteurs, séparer les votes initiaux de l’arbitrage et relever les décisions impossibles. | Les tests automatisés portent sur le calcul et la restitution. Une évaluation avec des participants et un protocole local reste à conduire. |
