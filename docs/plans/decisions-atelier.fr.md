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

## 1. Comparer les pixels sur le site

Deux fichiers PNG peuvent contenir la même image alors que seul l’un porte un commentaire. La comparaison des fichiers entiers ne les relie pas. Depuis `imaging/`, la commande suivante effectue les deux contrôles. Choisissez des chemins privés et un fichier de sortie distinct pour chaque rapport.

```sh
uv run --locked python -m workshop_ml.input_profile /site/train/manifest.json --test-manifest /site/test/manifest.json --compare-files --compare-pixels /site/review/pixels.json > /site/review/input-profile.json
```

Le [lecteur](../../imaging/workshop_ml/images.py) fournit les pixels après ses propres conversions. L’outil parcourt toutes les coupes par tuiles de 512 pixels de côté au maximum. Il calcule une empreinte SHA-256 qui inclut la grille, la forme des tuiles et le type numérique. L’ordre des octets est harmonisé. Pour les pixels flottants, +0 et −0 représentent la même valeur. L’outil les ramène à un zéro commun dans une copie temporaire de la tuile. Les autres valeurs restent distinctes, sans tolérance numérique. Une même empreinte ne compte qu’une fois par paire de partitions. Les empreintes restent en mémoire et seules les tailles des intersections sont écrites dans `pixel_overlaps`. Le fichier local doit être nouveau. Les profils importables gardent leur format et leur contenu.

Une égalité des pixels peut aussi correspondre à deux images uniformes ou à des grilles ayant des métadonnées spatiales différentes. La transformation affine et les masques ne participent pas à la comparaison. Une compression avec perte peut rompre l’égalité. Vérifiez la provenance des cas sur place avant de modifier une partition. Ne cumulez pas les décomptes de fichiers et de pixels, qui peuvent décrire les mêmes copies. Les [tests du profil](../../imaging/tests/test_input_profile.py) couvrent notamment les métadonnées PNG, les différences de profondeur numérique et le dernier pixel d’une coupe supplémentaire.

### Retrouver les copies tournées ou réfléchies

[Tampu et coll.](https://doi.org/10.1038/s41597-022-01618-6) décrivent en tomographie par cohérence optique des images distribuées après augmentation par rotation et réflexion. Ils montrent aussi l’effet du découpage des données sur l’évaluation. Séparez d’abord les patients et les examens avant de produire les variantes. Pour examiner une collection déjà constituée, ajoutez `--compare-orientations` à la commande ci-dessus et choisissez un nouveau nom de rapport.

L’option couvre les huit symétries du carré, dont l’identité. [Cohen et Welling, sections 4.2 et 4.3](https://proceedings.mlr.press/v48/cohenc16.html) décrivent les rotations et réflexions sur la grille. Notre choix consiste à conserver la plus petite des huit empreintes SHA-256 comme clé du groupe. Une rotation ou une réflexion permute les huit vues et conserve cette clé. Un quart de tour échange la hauteur et la largeur d’une image rectangulaire. Le lecteur applique la même transformation à toutes les coupes et conserve l’ordre des canaux. Le traitement par tuiles évite de matérialiser les huit volumes en mémoire, au prix de huit parcours.

Dans le rapport local de version 2, `orientation_overlaps` compte les groupes communs à deux partitions, identité comprise. Avec une image en apprentissage et uniquement sa copie tournée distincte en test, ce champ vaut 1 et `pixel_overlaps` vaut 0 pour cette paire. Deux orientations présentes de part et d’autre comptent aussi pour un seul groupe. La différence entre les deux nombres ne mesure donc pas le nombre de copies transformées. Les rotations interpolées, les recadrages et les coupes voisines peuvent échapper au contrôle. Une correspondance invite à examiner la provenance des images. Elle ne permet pas de déduire une identité de patient.

### Décider quand suspendre une évaluation

Une partition peut présenter deux problèmes différents. Un pseudonyme commun fournit un motif de relecture. Une ligne sans pseudonyme empêche de vérifier le patient correspondant, même si les fichiers diffèrent. [CLAIM 2024, item 20](https://rsna.github.io/claim/item-20.html) demande de documenter le niveau auquel les partitions sont disjointes. L’étude de [Tampu et coll.](https://doi.org/10.1038/s41597-022-01618-6) illustre le risque de surestimation en cas de découpage inadéquat. Ces observations motivent la vérification avant évaluation. Les deux options et le code de sortie sont des choix de l’atelier.

- `--fail-on-overlap` examine les pseudonymes déclarés et les comparaisons activées par la commande. Une correspondance entre validation et test suffit, même si l’apprentissage ne partage aucun cas avec ces partitions.
- `--require-pseudonyms` vérifie la présence d’un pseudonyme non vide pour chaque cas, y compris dans la partition d’apprentissage. Cette option ne vérifie pas la cohérence du codage entre sites.

Les deux options exigent au moins deux manifestes. Le programme réutilise les décomptes de la même exécution, sans relire un rapport sur disque. En cas d’échec d’une condition, le code `3` permet au script appelant de suspendre l’évaluation et de demander une relecture. Le diagnostic indique le contrôle et les partitions concernés. Le profil importable ne contient aucune donnée issue des comparaisons de pixels. La décision sur les partitions reste locale et aucune image n’est déplacée.

### Repérer une régression dans les contrôles d’imagerie

Sur une même image, modifier un commentaire PNG change les octets du fichier et conserve les pixels. Tourner l’image d’un quart de tour conserve son groupe d’orientations. Modifier ensuite un seul pixel doit rompre la correspondance. La [matrice de tests](../../imaging/tests/test_input_profile_matrix.py) fixe à l’avance les décomptes attendus pour chaque paire de partitions. Elle croise dix scénarios avec les 24 combinaisons valides des options de comparaison et de blocage. Elle vérifie aussi qu’inverser l’ordre des cas laisse les rapports et les diagnostics inchangés.

Les [tests de géométrie](../../imaging/tests/test_input_profile_views.py) comparent les huit orientations calculées par tuiles aux transformations de l’image entière avec NumPy. Le lecteur de test vérifie que chaque pixel de chaque plan est lu exactement une fois par orientation, y compris au bord d’une tuile de 512 pixels. Les [tests DICOM et NIfTI](../../imaging/tests/test_input_profile_formats.py) distinguent l’égalité des mesures après décodage de l’alignement spatial d’un masque.

Ces tests utilisent des données synthétiques. Ils détectent des changements de comportement du logiciel. La dérive des images acquises sur un site et celle des performances d’un modèle exigent un suivi distinct sur des données représentatives.

## 2. Relire deux prédictions de Dice nul

Supposons que la référence contienne une région. Si le premier modèle ne trace rien et que le second trace une région entièrement à côté, les deux Dice valent zéro. Le rapport de version 2 distingue ces comportements dans la cellule `empty` → `disjoint` de `positive_case_transitions.counts`. Les lignes correspondent au modèle initial et les colonnes au candidat. La somme des neuf cellules donne le nombre de cas positifs. Chaque volume ne compte qu’une fois après cumul des intersections sur toutes ses coupes.

Dans l’[exemple synthétique des tests](../../imaging/tests/test_paired_masks.py), le patient A a deux cas positifs et B en a un. Le premier modèle recouvre la référence dans les deux cas de A et rend une prédiction vide pour B. Le candidat trace une région disjointe pour l’un des cas de A et touche la référence dans les deux autres cas.

| Fraction de cas sans recouvrement | Modèle initial | Candidat |
| --- | ---: | ---: |
| Patient A | 0/2 | 1/2 |
| Patient B | 1/1 | 0/1 |
| Moyenne à poids égal par patient | 50 % | 25 % |

Le nombre brut de cas sans recouvrement reste de un sur trois pour chaque modèle. La moyenne par patient baisse de 25 points. Le rapport présente les deux lectures car elles répondent à des questions différentes. L’intervalle de l’écart réutilise le [rééchantillonnage apparié](validation-scientifique.fr.md) des patients. Sans référence positive, la grille contient des zéros et le taux est indisponible. Les références vides contribuent toujours à la mesure distincte des faux positifs.

Le critère de recouvrement accepte un seul pixel commun. Il décrit l’absence totale de contact avec la référence au niveau du cas. Un masque couvrant tout le champ pourrait satisfaire ce critère et rester inutilisable. Examinez aussi le Dice et les images. Pour étudier des lésions individuelles, il faudrait définir les objets et leur règle d’appariement.

## 3. Refaire le calcul après une décision

Le [parcours de démonstration](../../website/templates/website/demo.html) présente les calculs après une tentative. Après une réponse correcte, ils sont accessibles à l’étape suivante et dans le récapitulatif. Les trois établissements fictifs ont des variations de Dice de −1, 0 et −13 points. À poids égal par site, la variation moyenne est de −14/3, soit environ −4,67 points. Gamma perd plus de cinq points. La consigne de cet exercice suffit donc à mettre le modèle en quarantaine. Une perte de cinq points exactement n’excède pas cette limite.

Dans le dernier exercice, A et B suivent le protocole v1. Leurs erreurs absolues moyennes valent 4/10 et 2/10. C affiche 1/8 avec le protocole v2. Retenir la plus petite valeur brute ferait choisir C sans comparaison à protocole constant. Le calcul cherche A par son nom, vérifie les dénominateurs et compare les fractions avant arrondi. L’option « Aucune amélioration démontrée » permet de répondre même si toutes les comparaisons sont indisponibles ou si aucune erreur ne diminue.

Les [tests Django](../../website/test_release.py) vérifient les corrigés en quatre langues, la limite stricte, l’égalité des taux, l’ordre des essais, un effectif nul et la remise à zéro. Les cas fictifs ne déclenchent aucune tâche d’entraînement ou de diffusion.

## 4. Faire relire une synthèse par deux personnes

Le [programme de relecture](../../imaging/benchmarks/citation_review.py) fonctionne hors ligne avec une série de réponses figées. Il ne consulte aucun moteur de recherche et ne sollicite aucun modèle pour noter ses propres réponses. Définissez les questions et leurs critères de jugement avant de recueillir les réponses. Conservez une ligne logique par question, y compris si le service ne répond pas. Le logiciel ne peut pas découvrir qu’une question a été omise du fichier d’entrée.

### Préparer les grilles

Dans un dossier privé extérieur au dépôt, enregistrez une liste JSON. Pour chaque réponse, ajoutez un identifiant opaque et unique aux champs `status` et `statements` de la synthèse. Conservez le texte et les citations dans leur ordre d’origine. Voici un jeu entièrement fictif.

```json
[
  {
    "id": "Q1",
    "status": "generated",
    "statements": [
      {
        "text": "Les deux images proviennent du même centre.",
        "citations": [{"quote": "Deux images ont été utilisées."}]
      },
      {"text": "Le second modèle est plus rapide.", "citations": []}
    ]
  },
  {"id": "Q2", "status": "no_evidence", "statements": []}
]
```

Les réponses rédigées (`generated`), les extraits (`extractive`) et les extraits affichés pendant le démarrage du service (`warming`) restent séparés. Utilisez `no_evidence` en l’absence de preuve et `unavailable` pour une réponse indisponible. Ces deux derniers états exigent une liste vide. Le jeu doit contenir au moins une question.

Depuis `imaging/`, créez deux grilles vierges avant toute cotation. Les redirections écrivent dans des fichiers distincts. Choisissez des chemins ne contenant pas de travail à conserver.

```sh
uv run --locked python -m benchmarks.citation_review /site/review/answers.json > /site/review/a.json
uv run --locked python -m benchmarks.citation_review /site/review/answers.json > /site/review/b.json
```

Chaque grille contient le texte des affirmations et des extraits, sans les titres ni le mode de génération. Le texte peut lui-même révéler la provenance. Distribuez les grilles séparément sur le site et empêchez chaque lecteur de consulter les réponses de l’autre avant la clôture. L’empreinte SHA-256 lie les grilles au contenu JSON figé, y compris aux métadonnées des sources. Le programme contrôle aussi les textes, les passages, leur ordre et les identifiants. Il refuse deux chemins vers un même fichier. Il ne vérifie ni l’identité ni l’indépendance des lecteurs.

### Coter puis comparer

- Pour `supported`, demandez si les passages réunis étayent **toute** l’affirmation, réserves comprises. Saisissez `true` si oui, `false` si non et laissez `null` pour une cotation manquante. Sans citation, la valeur est fixée à `false`.
- Pour `contributes`, demandez si ce passage apporte une preuve pertinente pour au moins un élément de l’affirmation. Utilisez les mêmes trois valeurs. Dans Q1, le passage établit le nombre d’images et laisse leur origine indéterminée. Il contribue donc à l’affirmation sans la justifier entièrement.

```sh
uv run --locked python -m benchmarks.citation_review /site/review/answers.json --reviews /site/review/a.json /site/review/b.json > /site/review/summary.json
```

Le bilan compte chaque affirmation et chaque passage dans son groupe. Pour chaque lecteur, `fraction_among_rated` divise les oui par les cotations présentes. Pour les affirmations, `coverage_including_uncited` ajoute au dénominateur les affirmations sans citation. Le dénominateur est fourni dans `coverage_denominator`. Une valeur manquante reste comptée à part. Si le dénominateur est nul, le taux vaut `null`. Présentez les effectifs manquants avec les fractions avant de comparer deux systèmes.

Les désaccords portent seulement sur les éléments cotés par les deux lecteurs. Les affirmations sans citation ne fabriquent aucun accord. Le bilan ne contient ni texte, ni identifiant de question, ni empreinte. Les [tests du calcul](../../imaging/tests/test_citation_review.py) vérifient ces règles sur des réponses fictives, dont une produite par le résolveur du portail. Cette mesure évalue le lien avec les passages fournis. Pour juger la véracité scientifique ou la pertinence pour la question initiale, il faut encore examiner les articles et le contexte.

## Épreuves suivantes

| Domaine | Épreuve à préparer | Limite à documenter |
| --- | --- | --- |
| Explication par occlusion | Comparer les cartes sur les mêmes images avant et après réinitialisation des poids, à cible et découpage fixes. Consigner aussi les sorties du modèle. | [Adebayo et coll., NeurIPS 2018](https://proceedings.neurips.cc/paper/2018/hash/294a8ed24b1ad22ec2e7efea049b8737-Abstract.html) motivent ce contrôle de sensibilité. Il ne prouve pas l’utilité des cartes pour un lecteur. |
| Étude fédérée | Rejouer chaque décision avec la même politique, les mêmes contributions et les mêmes lots locaux. Comparer les écarts par hôpital et compter les évaluations absentes. | Les [résultats par centre en imagerie fédérée](https://www.nature.com/articles/s41598-026-47631-2) justifient un examen local. Les gains et seuils ne se transposent pas d’une étude à l’autre. |
| Usage réel | Soumettre des cas inédits à deux lecteurs, séparer les votes initiaux de l’arbitrage et relever les décisions impossibles. | Les tests automatisés portent sur le calcul et la restitution. Une évaluation avec des participants et un protocole local reste à conduire. |
