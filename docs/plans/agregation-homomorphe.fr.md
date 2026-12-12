# Dimensionner et vérifier l'agrégation homomorphe de trois hôpitaux

## Périmètre

Au commit `03bdc8a`, AIMER utilise BGV avec Lattigo v6.3.0 pour évaluer un circuit de somme pondérée. Chaque hôpital entraîne son modèle localement. Le coordinateur applique les poids publics aux contributions chiffrées. Les trois évaluateurs vérifient les candidats en clair dans leur espace autorisé et participent à l'ouverture de l'agrégat. La confidentialité d'une contribution dépend donc aussi des personnes qui disposent des candidats, des autres contributions et du modèle publié. [Description du protocole AIMER](../fr/secure-aggregation.md)

Les travaux de Mouchet et ses collègues décrivent les opérations collectives sur réseaux euclidiens et étudient une construction multiparti BFV dans le modèle semi-honnête. AIMER emploie BGV pour ce circuit précis. Ses opérations sont l'addition de chiffrés et la multiplication par un entier public. Les mesures de ce document concernent ces opérations, l'encodage et l'ouverture collective. [Mouchet et al., PoPETs 2021](https://petsymposium.org/popets/2021/popets-2021-0071.php)

## Plan d'action

| Constat dans le projet | Changement | Vérification |
| --- | --- | --- |
| Les paramètres du binaire et le découpage en blocs figurent dans le code Go. Le guide renvoie à une autre version de Lattigo. | Publier un profil JSON calculé à partir du binaire installé et corriger les références du guide. | Comparer les tailles annoncées avec les fichiers effectivement produits, jusque dans un dernier bloc partiel. |
| L'opérateur doit connaître le nombre de coordonnées fédérées pour prévoir le volume des contributions. Les tampons du modèle ont un traitement distinct. | Ajouter une commande locale qui compte les coordonnées de la même architecture que l'évaluateur et interroge le profil du binaire. | Exécuter le dimensionnement du modèle pris en charge sans jeu de données, clé d'étude ni poids entraînés. |
| Le test Go couvre deux blocs avec les poids 1, 2 et 3. La précision de la moyenne et le volume par phase ne sont pas publiés pour les valeurs et poids extrêmes. | Contrôler la borne de la somme signée et exécuter des tours synthétiques de part et d'autre de la limite d'un bloc. | Comparer chaque numérateur ouvert à une référence entière, puis la moyenne à sa référence avant conversion dans le type du modèle. Mesurer séparément tailles de fichiers et durées. |

## Profil du circuit installé

La commande `aimer-fhe profile 16385` écrit un objet JSON sur la sortie standard. Elle demande uniquement le nombre de coordonnées. Le binaire accepte de 1 à 536 870 912 coordonnées et calcule les tailles sans allouer un vecteur de cette longueur. Le champ `version` identifie le format du profil. Les paramètres viennent de l'instance BGV de l'exécutable. Pour la version évaluée, le degré et le nombre d'emplacements valent 16 384. Le module du texte clair vaut 1 125 899 904 679 937. Les longueurs binaires **effectives** des quatre nombres premiers de Q sont 56, 56, 56 et 55 bits, celle du premier de P est de 56 bits. [Paramètres et sérialisation](../../imaging/secureagg/main.go) · [Calcul du profil](../../imaging/secureagg/profile.go)

Le format de fichier commence par un compteur sur 8 octets. Chaque bloc chiffré contient deux polynômes, une part d'ouverture en contient un. Les coefficients sont sérialisés sur 8 octets pour chacun des quatre modules Q. Un vecteur de 16 385 coordonnées utilise donc deux blocs, soit **2 097 160 octets pour une contribution ou pour la somme** et **1 048 584 octets pour une part**. Le flux d'entiers en clair occupe 131 088 octets. Ces tailles décrivent un fichier individuel. Les copies, enveloppes signées, clés, échanges TLS et besoins temporaires du système de fichiers sont à budgéter séparément.

Au maximum, trois poids effectifs de 1 000 000, une valeur absolue de 32 et l'échelle 2²⁰ donnent un numérateur de 100 663 296 000 000 en valeur absolue. La limite centrée est de 562 949 952 339 968. L'opération de somme vérifie que le poids total effectif permet de rester dans cette limite pour toute entrée admise. L'arrondi à l'entier le plus proche induit au plus 2⁻²¹ d'erreur sur chaque entrée remise à l'échelle. La moyenne pondérée de ces erreurs respecte la même borne puisque les poids sont positifs. Une conversion ultérieure vers le type numérique du modèle peut introduire son propre arrondi. [Tests des limites et du format binaire](../../imaging/secureagg/profile_test.go)

## Préparer un tour du modèle fédéré

Depuis l'environnement d'imagerie, `python -m workshop_ml.secure_round plan` construit l'architecture sur le périphérique PyTorch `meta` pour accéder aux formes des paramètres. Il utilise la même sélection que l'évaluateur. Les tampons privés sont exclus du compte. Cette commande locale fonctionne sans clé d'étude, image médicale ou checkpoint entraîné. Le nombre de tenseurs figure dans `tensor_count` et le profil Go dans `profile`. [Commande opérateur](../../imaging/workshop_ml/secure_round.py) · [Test avec le binaire installé](../../imaging/tests/test_secure_round_plan.py)

Pour U-Net ResNet-18, le plan mesuré compte **92 tenseurs et 14 328 209 coordonnées**, soit 875 blocs. Un flux chiffré occupe **917 504 008 octets**, une part d'ouverture 458 752 008 octets et le flux d'entiers 114 625 680 octets. Trois contributions chiffrées représentent à elles seules 2 752 512 024 octets avant la somme. Ce dimensionnement utilise les formes du vrai modèle et le format du binaire. Les essais chiffrés sur vecteurs synthétiques ci-dessous contrôlent le résultat pour un et deux blocs.

## Vérification du circuit sur données synthétiques

Depuis `imaging`, avec `aimer-fhe` dans le PATH ou `AIMER_FHE_BIN` renseigné, exécuter `uv run --locked --extra rag python -m benchmarks.secure_aggregation --output reports/secure-aggregation/run.json`. La CI publie ce rapport et le plan du modèle dans l'artefact `benchmark-secure-aggregation`. Le rapport identifie le commit, le profil, la plateforme de calcul et l'empreinte SHA-256 du binaire.

Chaque essai crée une nouvelle clé collective à trois participants et utilise le vrai binaire pour chiffrer, pondérer, additionner et ouvrir le résultat. Les valeurs synthétiques comprennent +32, −32 et des demi-pas positifs et négatifs. Le témoin en clair calcule l'arrondi au pair par arithmétique entière, indépendamment de l'encodeur NumPy du projet. Après ouverture, il compare chaque numérateur et vérifie séparément la moyenne avant conversion vers le type du modèle. [Benchmark](../../imaging/benchmarks/secure_aggregation.py) · [Tests de vérification](../../imaging/tests/test_secure_aggregation_benchmark.py)

| Coordonnées | Blocs | Effectifs déclarés | Poids effectifs | Octets par contribution ou somme | Octets par part |
| ---: | ---: | --- | --- | ---: | ---: |
| 16 383 | 1 | 1, 1, 1 | 1, 1, 1 | 1 048 584 | 524 296 |
| 16 384 | 1 | 1 000 000, 1, 2 | 3, 1, 2 | 1 048 584 | 524 296 |
| 16 385 | 2 | 1 000 000 par site | 1 000 000 par site | 2 097 160 | 1 048 584 |

Les **49 152 numérateurs** ouverts ont tous correspondu à la référence entière. Le maximum observé en valeur absolue atteint 100 663 296 000 000. Dans chacun des trois essais, l'écart maximal de la moyenne avec les entrées synthétiques avant quantification atteint exactement 2⁻²¹, soit 0,000000476837158203125. Les tailles de fichiers mesurées coïncident avec le profil.

Les temps en secondes du champ `phase_seconds` incluent les lancements de processus Go et leurs accès aux fichiers locaux. Les trois contributions et les trois parts sont traitées successivement. Ces durées caractérisent la machine d'essai. La latence réseau entre établissements, les revues de modèles et le temps d'un tour Flower complet demandent des mesures distinctes.

## Justification des choix

Brakerski, Gentry et Vaikuntanathan décrivent une construction homomorphe par niveaux. Pour le calcul demandé dans AIMER, la profondeur se limite aux produits par des poids publics et aux additions. L'essai porte sur le circuit déjà déployé, sans opération de rafraîchissement par bootstrapping. [Brakerski et al., article original](https://eprint.iacr.org/2011/277)

McMahan et ses collègues pondèrent les modèles locaux par le nombre d'exemples dans FedAvg. AIMER applique en plus un plafond qui limite chaque hôpital à la moitié du poids effectif total. La référence en clair doit reproduire ce plafond avant de comparer des sommes. [McMahan et al., AISTATS 2017, algorithme 1](https://proceedings.mlr.press/v54/mcmahan17a/mcmahan17a.pdf#page=5)

Une somme exacte dans un anneau modulaire peut représenter un entier signé différent de la somme attendue lorsque celle-ci sort de l'intervalle centré. Kairouz et ses collègues examinent cet effet dans le contexte de l'agrégation sécurisée. Pour AIMER, la borne se déduit des valeurs admises, de l'échelle et des poids effectifs. L'erreur due à l'arrondi en virgule fixe se mesure séparément. [Kairouz et al., ICML 2021, « Modular Clipping »](https://proceedings.mlr.press/v139/kairouz21a/kairouz21a.pdf#page=7)

Les recommandations de 2024 pour l'implémentation du chiffrement homomorphe distinguent paramètres fonctionnels et estimation de sécurité. Le profil de capacité et les tests ci-dessous servent à vérifier le dimensionnement et la correction numérique. Une estimation de la sécurité concrète demande d'analyser les paramètres et le modèle de menace du déploiement. La politique de sécurité de Lattigo détaille aussi les précautions propres aux protocoles multipartites et à la réutilisation des parts. [Security Guidelines for Implementing Homomorphic Encryption](https://doi.org/10.62056/anxra69p1) · [Lattigo v6.3.0, politique de sécurité](https://github.com/tuneinsight/lattigo/blob/v6.3.0/SECURITY.md)
