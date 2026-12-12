# Fausses alertes sur quatre examens externes sans polype annoté

## Protocole fixé avant l’inférence

Les trois modèles ont été entraînés sur Kvasir-SEG. Pour ce test externe, nous utilisons la cohorte 002 de REAL-Colon, acquise à l’Ospedale Nuovo Regina Margherita de Rome. Chaque vidéo correspond à un patient. Sur les quinze examens du centre, quatre indiquent zéro lésion dans le registre de la version 2. Nous prenons ces quatre examens et vérifions que chacun de leurs fichiers XML existe et ne contient aucun objet annoté. Ce double contrôle fonde la référence négative. [Biffi et al., *Scientific Data*, 2024](https://doi.org/10.1038/s41597-024-03359-0) · [Étude d’acquisition italienne](https://clinicaltrials.gov/study/NCT04884581) · [REAL-Colon v2, Biffi et al., données sous CC BY 4.0](https://doi.org/10.25452/figshare.plus.22202866.v2)

Dans chaque vidéo de longueur N, nous divisons l’intervalle [0,1 N ; 0,9 N[ en trente intervalles de même largeur. Dans chacun, le programme prend la première image rencontrée dans l’ordre des membres de l’archive Figshare, qui diffère de l’ordre temporel. Cette règle déterministe couvre la partie centrale de la vidéo et donne le même poids aux quatre patients, quelle que soit la durée de l’examen. Elle conserve les images selon leur position, y compris si leur qualité est médiocre. Le manifeste identifie les fichiers JPEG et leurs annotations par empreinte SHA-256. [Programme d’acquisition](real_colon_frames.py)

Nous reprenons les trois fichiers de modèle de la [comparaison interne sur Kvasir-SEG](predictions.fr.md). Chaque état numérique est contrôlé contre l’empreinte publiée. Le test recherche aussi un éventuel recouvrement exact avec les 1 000 images Kvasir-SEG après le même redimensionnement RGB à 96 × 96 pixels. Le seuil reste un logit strictement positif, sans filtre de surface ou de durée. **Une fausse alerte est une image de référence négative sur laquelle le modèle marque au moins un pixel.** Nous rapportons le nombre d’images en alerte sur 30 par examen, puis sur 120. La proportion de la surface marquée et les comparaisons appariées distinguent les changements de masque des changements de décision à l’échelle de l’image. [Programme de mesure](external_false_alerts.py)

## Reproduction

Depuis la racine du dépôt, préparer la révision du moteur, son image Docker et le répertoire `reproduction-bgv` selon la [recette BGV](README.md#reproduire-sur-linux-avec-docker). Télécharger le ZIP et les deux listes Kvasir-SEG selon la [recette du premier essai](predictions.fr.md#reproduire-la-comparaison). L’acquisition externe nécessite Python 3.11 ou ultérieur et un accès à Figshare. Les deux commandes d’inférence et d’entraînement s’exécutent ensuite hors réseau. Les dossiers `real-colon-input` et `reproduction-bgv/averages` doivent être nouveaux.

```sh
python3 docs/etat-art/experience/real_colon_frames.py real-colon-input

docker run --rm --network none --entrypoint python \
  -e PYTHONPATH=/study -e AIMER_FHE_BIN=/usr/local/bin/aimer-fhe \
  -e OMP_NUM_THREADS=1 -e OPENBLAS_NUM_THREADS=1 -e MKL_NUM_THREADS=1 \
  -v "$(cd ../aimer-bgv-12c7045/imaging && pwd):/study:ro" \
  -v "$PWD/docs/etat-art/experience:/protocol:ro" -v "$PWD/kvasir-input:/data:ro" \
  -v "$PWD/reproduction-bgv:/out" aimer-bgv:12c7045 \
  /protocol/held_out_predictions.py /data/kvasir-seg.zip /data /out/kvasir.json \
  --save-aggregates /out/averages

docker run --rm --network none --entrypoint python \
  -e PYTHONPATH=/study -e OMP_NUM_THREADS=1 -e OPENBLAS_NUM_THREADS=1 -e MKL_NUM_THREADS=1 \
  -v "$(cd ../aimer-bgv-12c7045/imaging && pwd):/study:ro" \
  -v "$PWD/docs/etat-art/experience:/protocol:ro" -v "$PWD/kvasir-input:/data:ro" \
  -v "$PWD/real-colon-input:/rome:ro" -v "$PWD/reproduction-bgv:/out" aimer-bgv:12c7045 \
  /protocol/external_false_alerts.py /rome /out/averages /data/kvasir-seg.zip /out/rome.json
```
