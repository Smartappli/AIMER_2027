# Une carte d’occlusion dépend-elle des poids appris et du remplissage ?

Sur chacune des 120 images réservées de Kvasir-SEG, nous avons mesuré la probabilité moyenne de premier plan à l’intérieur du masque de référence. Nous avons ensuite remplacé successivement chaque cellule d’une grille de 4 × 4 couvrant l’image de 96 × 96 pixels. Le score de la cellule est la probabilité initiale moins celle obtenue après remplacement. Une valeur négative indique que le remplacement a augmenté la probabilité moyenne dans la région annotée. La région, l’image et la grille sont identiques dans les quatre conditions. Le contrôle par réinitialisation reprend la question expérimentale d’Adebayo et de ses collègues. [Article de NeurIPS](https://proceedings.neurips.cc/paper/2018/hash/294a8ed24b1ad22ec2e7efea049b8737-Abstract.html) · [Code d’occlusion exécuté](https://github.com/Smartappli/AIMER_2027/blob/78f17739a08a69ee48887c4d504a9ed029c68a3c/imaging/workshop_ml/explain.py)

Le réseau entraîné provient de la moyenne plafonnée en clair du premier essai. Le témoin est la même architecture créée avec la graine 41 avant tout apprentissage, avec ses paramètres et ses statistiques de normalisation initiaux. Pour chaque réseau, nous avons rempli les cellules soit avec la moyenne de chaque canal sur l’image, soit avec zéro dans l’espace d’entrée du modèle. La comparaison porte sur les 16 variations signées de chaque image. Elle comprend la corrélation des rangs de Spearman avec rang moyen en cas d’égalité, le nombre de signes strictement opposés et la présence d’au moins un maximum commun. Une carte constante rend la corrélation indéfinie. [Partition et modèle de départ](predictions.fr.md) · [Programme de comparaison](paired_occlusion.py) · [Scores par image et par cellule](paired-occlusion.json)

| Paire de conditions | Corrélation médiane sur 120 images | Cellules de signes opposés / 1 920 | Images avec maximum commun / 120 |
| --- | ---: | ---: | ---: |
| Entraîné / initial, remplissage moyen | 0,272 | 873 | 64 |
| Entraîné / initial, remplissage zéro | 0,437 | 746 | 59 |
| Moyen / zéro, réseau entraîné | 0,672 | 525 | 94 |
| Moyen / zéro, réseau initial | 0,728 | 498 | 82 |

Deux exécutions ont produit le même rapport à l’octet près (SHA-256 `7d5840fe159ca089e7c63d7c3b940de8ee3ed6982cc25b7c330f59e776b47e86`). Aucune des 480 cartes n’était constante. Avec le remplissage moyen, les deux réseaux conservent une cellule maximale commune dans 64 images, alors que le classement des seize cellules varie sensiblement. Sur le seul réseau entraîné, changer le remplissage suffit à inverser le signe de 525 effets. Une carte présentée à un lecteur doit donc préciser comment les zones ont été masquées. L’expérience porte sur une initialisation témoin et sur des lésions dont le masque est fourni. Déterminer si la carte aide un endoscopiste à repérer une lésion demanderait une étude de lecture indépendante.

## Reproduction

Suivre la [recette Kvasir-SEG](predictions.fr.md) en ajoutant `--save-aggregates /out/averages` à la commande de prédiction pour conserver les poids. Depuis la racine du dépôt, exécuter ensuite ces commandes avec l’image d’imagerie déjà construite. Le programme contrôle l’empreinte des données de partition et celle des poids entraînés avant de calculer les cartes.

```sh
git worktree add --detach ../aimer-xai-78f1773 78f17739a08a69ee48887c4d504a9ed029c68a3c
docker run --rm --network none --entrypoint python \
  -e PYTHONPATH=/study -e OMP_NUM_THREADS=1 -e OPENBLAS_NUM_THREADS=1 \
  -v "$(cd ../aimer-xai-78f1773/imaging && pwd):/study:ro" \
  -v "$PWD/docs/etat-art/experience:/protocol:ro" -v "$PWD/kvasir-input:/data:ro" \
  -v "$PWD/reproduction-bgv/averages:/models:ro" -v "$PWD/reproduction-bgv:/out" \
  aimer-bgv:12c7045 /protocol/paired_occlusion.py \
  /data/kvasir-seg.zip /data /models/capped.safetensors /out/paired-occlusion.json
```
