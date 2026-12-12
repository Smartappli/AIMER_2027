# À quoi attribuer un écart de moyenne ?

Comparer la sortie d’une agrégation chiffrée à la moyenne pondérée par les effectifs bruts mêle deux effets dans AIMER. Le programme limite d’abord le poids du plus grand établissement. Il arrondit ensuite chaque coordonnée sur une grille de pas 2⁻²⁰. Nous avons mesuré séparément ces deux écarts et vérifié les entiers obtenus après ouverture collective. L’expérience prolonge le [benchmark de la révision 12c7045](https://github.com/Smartappli/AIMER_2027/blob/12c704563a03712754183a9a54dea7406f51ac91/imaging/benchmarks/secure_aggregation.py), dans lequel effectif et longueur variaient ensemble.

## Plan et résultats

Trois longueurs de vecteur (16 383, 16 384 et 16 385) sont croisées avec trois triplets d’effectifs (1/1/1, 1 000 000/1/2, 1 000 000 pour chacun). Trois exécutions par combinaison donnent 27 tours avec de nouvelles clés. Les coordonnées synthétiques et leur ordre dans chaque vecteur sont fixés. Seul l’ordre des essais est mélangé avec une graine publiée. Les répétitions vérifient la stabilité de la sortie lors du renouvellement des clés. Elles ne constituent pas des observations biologiques indépendantes.

| Question | Observation sur les 27 tours |
| --- | --- |
| L’ouverture rend-elle le numérateur entier attendu ? | 442 368 comparaisons coordonnée par coordonnée, toutes identiques à la référence entière à arrondi pair. |
| De combien la moyenne s’écarte-t-elle de la moyenne avant arrondi, à poids identiques ? | L’écart absolu maximal atteint 2⁻²¹ dans chaque tour. Les entrées comprennent des demi-pas construits à cet effet. |
| De combien la seule politique de pondération déplace-t-elle la moyenne avant arrondi ? | L’écart maximal vaut 0 dans les deux scénarios équilibrés et 1,8436906978 pour le scénario déséquilibré. Les poids effectifs de ce dernier sont 3/1/2. Les valeurs sont exprimées dans l’unité des coordonnées synthétiques. |
| Quel est le coût d’une coordonnée au-delà de 16 384 ? | Un fichier chiffré passe de 1 048 584 à 2 097 160 octets. L’accroissement de 1 048 576 octets correspond à un bloc. Une part d’ouverture passe de 524 296 à 1 048 584 octets. |

Le maximum de déplacement lié aux poids dépend des vecteurs choisis. Il ne prédit ni une variation du Dice ni un désavantage clinique pour un établissement. Les durées brutes incluent les appels de processus et les fichiers temporaires sur un seul hôte. Aucun débit entre hôpitaux n’a été mesuré. Les résultats intègrent les entrées, la version des bibliothèques et l’empreinte du binaire. [Plan exécutable](factorial.py) · [Mesures des 27 tours](mesures.json)

## Reproduire sur Linux avec Docker

Depuis la racine du dépôt contenant ce document, détacher la révision du moteur dans un second répertoire. Son image fournit les dépendances Python et le binaire Go. Le montage du répertoire d’imagerie rend le benchmark importable. Le répertoire de sortie doit être accessible en écriture au processus du conteneur.

```sh
git worktree add --detach ../aimer-bgv-12c7045 12c704563a03712754183a9a54dea7406f51ac91
docker build --target workshop -t aimer-bgv:12c7045 ../aimer-bgv-12c7045/imaging
mkdir -p ./reproduction-bgv
docker run --rm --network none --entrypoint python \
  -e PYTHONPATH=/study -e AIMER_FHE_BIN=/usr/local/bin/aimer-fhe \
  -e OMP_NUM_THREADS=1 -e OPENBLAS_NUM_THREADS=1 \
  -v "$(cd ../aimer-bgv-12c7045/imaging && pwd):/study:ro" \
  -v "$PWD/docs/etat-art/experience:/protocol:ro" \
  -v "$PWD/reproduction-bgv:/out" aimer-bgv:12c7045 \
  /protocol/factorial.py /out/mesures.json
```

Pour la mesure archivée, le moteur a été compilé depuis cette révision avec Go 1.27.5, CGO désactivé et `-trimpath`, puis monté dans un conteneur local de l’atelier avec ses dépendances d’imagerie. Le rapport enregistre les versions réellement chargées. Comparer les résultats numériques et les tailles par triplet d’effectifs et longueur de vecteur. Les clés et les durées changent à chaque exécution.
