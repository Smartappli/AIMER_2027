# Comparer les images de deux périodes sur un même site

Une équipe change de chaîne d’acquisition. La proportion d’examens positifs reste stable. Les images ont-elles gardé le même contraste ? Le [contrôle des classes](../../imaging/workshop_ml/validation.py) examine la répartition des annotations. Le [profil d’entrée](../../imaging/workshop_ml/input_profile.py) décrit les formats, les dimensions et les chevauchements. La [comparaison locale](../../imaging/workshop_ml/image_drift.py) complète ces contrôles par deux mesures des pixels décodés.

## Décisions et portée scientifique

Dans leurs expériences sur des images médicales, [Kore et coll., *Nature Communications*, 2024](https://pubmed.ncbi.nlm.nih.gov/38424096/) observent que le suivi des performances seul rend mal compte des changements d’entrées. La détection dépend notamment de la taille des échantillons. Leurs expériences motivent un suivi séparé des entrées. Elles ne valident ni les deux indicateurs retenus ici ni un seuil applicable à la coloscopie.

1. **Fixer la population à comparer.** Préparer deux manifestes locaux avec un champ `image` et un pseudonyme `patient` par cas. Utiliser le même codage des pseudonymes, la même modalité et la même échelle physique ou numérique. Le programme refuse les pseudonymes communs aux deux périodes, les fichiers de contenu binaire identique, les valeurs non finies et les mélanges de formats de lecture, de types numériques ou de canaux. Un format identique ne garantit pas des unités comparables. Pour un suivi longitudinal des mêmes patients, il faut une analyse appariée distincte.
2. **Mesurer avant la normalisation du modèle.** Par canal, l’intensité désigne la moyenne des pixels et le contraste leur écart-type avec le nombre total de pixels au dénominateur. Toutes les coupes d’un volume participent au calcul. Une normalisation par tuile pourrait masquer un décalage. Le lecteur fusionne les sommes de carrés centrées en tenant compte des différences entre moyennes des tuiles, selon le principe de [Chan, Golub et LeVeque, 1983](https://doi.org/10.1080/00031305.1983.10483115). Une tuile de bord pèse son nombre réel de pixels.
3. **Donner le même poids à chaque patient.** Le programme moyenne les mesures des images de chaque patient, puis compare les distributions de ces moyennes. Une longue séquence ne donne donc pas à son patient plus de poids dans la cohorte. Ce choix répond au problème d’agrégation discuté par [Reinke et coll., *Nature Methods*, 2024](https://pubmed.ncbi.nlm.nih.gov/38347140/). Au sein d’un patient, chaque image ou volume a le même poids.
4. **Distinguer le sens et l’ampleur du changement.** Le champ `change` donne la moyenne actuelle moins celle de référence. Le champ `wasserstein` donne la distance de Wasserstein d’ordre 1 entre distributions empiriques, dans les mêmes unités que la mesure. La distance prend en compte des déplacements qui se compensent dans la moyenne. Le calcul s’appuie sur [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.wasserstein_distance.html). [Ramdas, García Trillos et Cuturi, 2017](https://doi.org/10.3390/e19020047) présentent le cadre mathématique. Ici la distance est descriptive, sans test de significativité.

## Comment lire le rapport

Le champ `format` distingue les coupes DICOM (`dicom`), les autres images planes (`2d`), les volumes NIfTI (`volume`) et les lames lues par OpenSlide (`slide`). Une coupe DICOM et un PNG peuvent être codés sur huit bits sans mesurer la même grandeur. La commande refuse de les regrouper. Le catalogue continue à présenter les coupes DICOM comme des images en deux dimensions. Dans une même cohorte DICOM, vérifier en particulier la modalité, les unités et les paramètres d’acquisition sur le site.

Dans le [test synthétique](../../imaging/tests/test_image_drift.py), les moyennes par patient valent 2 et 10 pour la référence, puis 3, 6 et 9 pour la période actuelle. La moyenne reste à 6. Pour comparer des groupes de tailles différentes, on peut répartir chaque distribution en six parts de même masse.

| Distribution | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- |
| Référence | 2 | 2 | 2 | 10 | 10 | 10 |
| Période actuelle | 3 | 3 | 6 | 6 | 9 | 9 |
| Écart absolu | 1 | 1 | 4 | 4 | 1 | 1 |

La moyenne de ces six écarts vaut 2. Le rapport donne donc `change = 0` et `wasserstein = 2`. Dans un deuxième test, passer de deux pixels de valeurs 0 et 100 à deux pixels de valeurs 40 et 60 conserve l’intensité moyenne et réduit le contraste de 50 à 10.

## Quand demander une relecture

Par défaut, la commande décrit les deux cohortes sans seuil. Pour automatiser une vérification, définir les limites sur des périodes historiques jugées comparables et en consigner les raisons avant d’examiner la période actuelle. Tester ensuite la fréquence des alertes sur d’autres périodes stables et sur des perturbations connues. Le choix reste local. Les articles cités ne donnent pas de valeur universelle pour ces indicateurs.

| Option facultative | Condition qui déclenche la relecture |
| --- | --- |
| `--min-patients` | L’une des cohortes compte moins de patients distincts que le minimum demandé. |
| `--max-intensity-w1` | La distance entre distributions d’intensité dépasse le maximum sur au moins un canal. |
| `--max-contrast-w1` | La distance entre distributions de contraste dépasse le maximum sur au moins un canal. |

L’égalité à la limite est admise. Avec une limite explicite, le rapport conserve les mesures et indique les paramètres dans `review.limits`. La liste `review.outside_limits` distingue par exemple un effectif de référence insuffisant (`reference.patients`) et un écart sur le canal vert (`green.intensity`). Si cette liste contient au moins un élément, la commande renvoie le code `3` après émission du rapport. Un effectif insuffisant appelle à réunir davantage de cas et ne suffit pas à conclure à une dérive. Des données illisibles ou des limites invalides produisent le code `2` sans rapport.

Le calcul en virgule flottante peut placer une distance théoriquement égale à 3 juste au-dessus de 3. La comparaison accepte une différence relative d’au plus huit fois l’écart entre 1 et le flottant suivant, sans tolérance absolue. Cette marge numérique est un choix de l’atelier. Un maximum nul reste strict. Le rapport conserve la mesure calculée sans l’arrondir pour prendre la décision.

Un décodeur peut reprendre une valeur de métadonnée ou un chemin dans ses avertissements. La commande interrompt la comparaison si elle reçoit un avertissement Python ou un avertissement des journaux `pydicom` ou `nibabel.global`. Elle renvoie le code `2` et un diagnostic générique. Examiner les fichiers sur le site avant de recommencer.

## Comparer chaque site et chacun de ses appareils

Dans un [test synthétique](../../imaging/tests/test_site_drift.py), les intensités moyennes passent de 10 à 50 sur un appareil, et de 50 à 10 sur l’autre. À l’échelle du site, la distribution reste identique. Par appareil, les variations sont de +40 et −40. Le rapport permet de repérer les deux changements sans faire une nouvelle lecture des pixels pour chaque niveau.

Les travaux de [Zech et coll., *PLOS Medicine*, 2018](https://doi.org/10.1371/journal.pmed.1002683) montrent que les différences entre hôpitaux peuvent influencer l’évaluation d’un classifieur de radiographies thoraciques. [Guo et coll., 2026](https://pubmed.ncbi.nlm.nih.gov/42062639/) étudient les écarts de performance associés aux changements de scanner dans plusieurs modalités. Ces résultats motivent la lecture à deux niveaux. Ils ne permettent pas d’attribuer un changement observé à un appareil précis.

Depuis `imaging/`, ajouter deux alias stables à chaque cas, par exemple `"site": "nord"` et `"device": "scope1"`, puis lancer la commande suivante.

```sh
uv run --locked python -m workshop_ml.image_drift /site/reference/manifest.json /site/current/manifest.json --by-site-device
```

Utiliser de 1 à 80 lettres ASCII, chiffres, tirets ou traits de soulignement par alias. Éviter les identifiants réels. Seul le rapport local de version 2 reprend les alias. Un même code d’appareil peut désigner des équipements différents sur deux sites. Le codage des pseudonymes de patients doit en revanche être cohérent entre tous les sites et les deux périodes. La détection des fichiers répétés et des patients communs aux deux périodes intervient avant toute comparaison par groupe.

Dans `groups`, une ligne avec `device` à `null` regroupe le site. Si une personne a utilisé plusieurs appareils, elle contribue une fois à la moyenne du site et une fois à celle de chacun des appareils concernés. Il faut donc éviter de sommer les effectifs par appareil.

| Valeur de `status` | Lecture |
| --- | --- |
| `compared` | Les deux périodes ont des mesures d’image comparables selon les contrôles de format. |
| `reference_only` ou `current_only` | Le groupe n’apparaît que sur une période. Vérifier la disponibilité des cas et la stabilité des alias. |
| `incompatible_layout` | Le mélange de formats, de types numériques ou de canaux empêcherait une comparaison directe. Un appareil homogène reste analysable même si le site mélange plusieurs formats. |

Les groupes sans comparaison gardent leurs effectifs et un champ `channels` vide. Avec des limites actives, ils demandent une relecture. Sans cette option de regroupement, la commande conserve le rapport de version 1.

## Comparer la segmentation à modèle et protocole déclarés constants

Une variation d’intensité peut laisser la segmentation inchangée. À l’inverse, la qualité des prédictions peut baisser sur un appareil alors que le bilan du site reste stable. Pour étudier les deux questions sur les mêmes cas, ajouter `--with-segmentation` au regroupement par site et appareil.

```sh
uv run --locked python -m workshop_ml.image_drift /site/reference/manifest.json /site/current/manifest.json --by-site-device --with-segmentation
```

Dans chacun des deux manifestes, à côté de `cases`, renseigner `checkpoint_sha256` avec l’empreinte des poids et `protocol_sha256` avec celle du fichier décrivant le protocole. Ce dernier doit fixer notamment le prétraitement, le seuil de binarisation et les règles d’annotation. Les deux chaînes hexadécimales de 64 caractères minuscules doivent correspondre entre périodes. Le programme vérifie les déclarations. Pour établir la provenance des masques, il faut aussi conserver localement les fichiers et les traces d’inférence. Cette commande compare des prédictions déjà produites.

Chaque cas des deux périodes nécessite un masque de référence et une prédiction binaire dans deux fichiers distincts. Un exemple fictif de ligne du tableau `cases` figure ci-dessous.

```json
{"site": "nord", "device": "scope1", "patient": "p001", "image": "image.png", "mask": "reference.png", "prediction": "prediction.png"}
```

La commande compare les dimensions, le nombre de plans et, pour les volumes NIfTI, la transformation affine. Vérifier localement que l’image et les deux masques correspondent au même cas et à la même coupe. Pour les coupes DICOM, le lecteur ne contrôle ni la position, ni l’orientation, ni l’espacement physique. La commande accepte les masques binaires codés en 0 et 1 ou en 0 et 255. Elle interrompt l’analyse si une paire manque. Une référence négative se décrit avec un masque vide. Pour chaque groupe, `performance` conserve le nombre de cas et de patients éligibles, la moyenne de chaque période et sa variation signée. Le calcul porte sur les cas complets avant toute moyenne par patient.

| Question | Mesure | Limite facultative |
| --- | --- | --- |
| Les masques positifs sont-ils moins bien reproduits ? | Dice moyen sur les cas à référence positive | `--max-dice-drop` |
| La prédiction manque-t-elle entièrement la zone annotée ? | Fraction de cas positifs sans pixel commun, y compris les prédictions vides | `--max-no-overlap-rise` |
| Le modèle signale-t-il quelque chose sur les images négatives ? | Fraction de cas négatifs avec au moins un pixel prédit positif | `--max-fp-rise` |

Les limites expriment une dégradation absolue entre 0 et 1. Par exemple, une fréquence de fausses alertes qui passe de 0,10 à 0,13 augmente de 0,03, soit trois points de pourcentage. Il s’agit d’une fraction de cas, sans dimension temporelle. Un indicateur sans patients éligibles vaut `null`. Sa variation reste indéfinie et demande une relecture si une limite a été fixée pour cet indicateur. Avec la segmentation, `--min-patients` s’applique aussi séparément aux patients des classes positive et négative. Une même personne peut contribuer aux deux classes avec des examens différents.

Le choix des mesures suit le principe de [Maier-Hein et coll., *Metrics Reloaded*, 2024](https://pubmed.ncbi.nlm.nih.gov/38347141/), qui rattachent la métrique à la question évaluée. La séparation des références vides répond à une difficulté décrite par [Reinke et coll., 2024](https://pubmed.ncbi.nlm.nih.gov/38347140/). Les calculs reprennent les [contrôles des masques](../../imaging/workshop_ml/mask_metrics.py) de l’atelier. Contrairement à la [comparaison de deux modèles sur les mêmes cas](../../imaging/workshop_ml/paired_masks.py), les patients sont ici distincts entre périodes. Les écarts sont descriptifs. Une variation peut aussi refléter un changement de recrutement ou de pratique d’annotation.

La différence de deux moyennes arrondies peut amplifier l’erreur relative sur une petite variation. Pour un seuil de performance positif, la comparaison admet aussi une marge absolue égale à deux fois le plus grand pas de représentation des deux moyennes. Cette précaution évite de signaler à tort une baisse de 0,05 calculée comme 0,0500000000000001. Une limite de zéro reste stricte.

## Limites et suite de la vérification

Conserver le rapport sur le site. Même un agrégat peut être révélateur avec un très petit effectif. La commande laisse le profil destiné au catalogue et les décisions de diffusion inchangés.

Une différence peut provenir de la population recrutée, de l’appareil, du cadrage ou du prétraitement. Des images très différentes peuvent aussi partager ces deux mesures. Elles ignorent notamment la disposition spatiale des pixels et les dépendances entre canaux. En cas d’écart, vérifier les effectifs et les réglages, répéter l’analyse par appareil et mesurer séparément les performances sur des cas annotés. Un rapport sans écart ne démontre ni l’absence de dérive ni le maintien des performances.
