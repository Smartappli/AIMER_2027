# Fausses alertes sur quatre examens externes sans polype annoté

## Protocole fixé avant l’inférence

Les trois modèles ont été entraînés sur des images de Kvasir-SEG acquises au Vestre Viken Health Trust en Norvège. [Jha et al., description de la collecte, section 3](https://cms.simula.no/sites/default/files/publications/files/mmm_2020_kvasir_seg_debesh.pdf#page=4) Pour ce test externe, nous utilisons la cohorte 002 de REAL-Colon, acquise à l’Ospedale Nuovo Regina Margherita de Rome. Chaque vidéo correspond à un patient. Sur les quinze examens du centre, quatre indiquent zéro lésion dans le registre de la version 2. Nous prenons ces quatre examens et vérifions que chacun de leurs fichiers XML existe et ne contient aucun objet annoté. Ce double contrôle fonde la référence négative. [Biffi et al., *Scientific Data*, 2024](https://doi.org/10.1038/s41597-024-03359-0) · [Étude d’acquisition italienne](https://clinicaltrials.gov/study/NCT04884581) · [REAL-Colon v2, Biffi et al., données sous CC BY 4.0](https://doi.org/10.25452/figshare.plus.22202866.v2)

Pour chaque vidéo, nous divisons la plage allant de 10 % (inclus) à 90 % (exclus) de la vidéo en trente intervalles de même largeur. Dans chacun, le programme prend la première image rencontrée dans l’ordre des membres de l’archive Figshare, qui diffère de l’ordre temporel. Cette règle déterministe couvre la partie centrale de la vidéo et donne le même poids aux quatre patients, quelle que soit la durée de l’examen. Elle conserve les images selon leur position, y compris si leur qualité est médiocre. Le manifeste identifie les fichiers JPEG et leurs annotations par empreinte SHA-256. [Programme d’acquisition](real_colon_frames.py)

Nous reprenons les trois fichiers de modèle de la [comparaison interne sur Kvasir-SEG](predictions.fr.md). Chaque état numérique est contrôlé contre l’empreinte publiée. Le test recherche aussi un éventuel recouvrement exact avec les 1 000 images Kvasir-SEG après le même redimensionnement RGB à 96 × 96 pixels. Le seuil reste un logit strictement positif, sans filtre de surface ou de durée. **Une fausse alerte est une image de référence négative sur laquelle le modèle marque au moins un pixel.** Nous rapportons le nombre d’images en alerte sur 30 par examen, puis sur 120. La proportion de la surface marquée et les comparaisons appariées distinguent les changements de masque des changements de décision à l’échelle de l’image. [Programme de mesure](external_false_alerts.py)

## Résultats

Les 105 809 annotations XML des quatre vidéos étaient présentes, chacune sans objet annoté. Les 120 images sélectionnées étaient distinctes après redimensionnement et aucune n’était identique à l’une des 1 000 images de Kvasir-SEG sur la grille d’entrée. L’inférence a porté sur 1 105 920 pixels par modèle. [Manifeste, résultats par image et par examen](real-colon-false-alerts.json)

| Examen | Images négatives | Alertes, clair par effectif | Alertes, clair plafonné | Alertes, BGV plafonné |
| --- | ---: | ---: | ---: | ---: |
| 002-001 | 30 | 28 | 28 | 28 |
| 002-012 | 30 | 29 | 29 | 29 |
| 002-013 | 30 | 29 | 29 | 29 |
| 002-015 | 30 | 29 | 29 | 29 |
| **Ensemble** | **120** | **115** | **115** | **115** |

Les modèles ont signalé **les mêmes 115 images sur 120 (95,83 %)**. Le plafonnement en clair a fait passer la surface marquée de 379 821 pixels (34,34 % de la grille cumulée) à 337 050 (30,48 %). Il a changé la classe de 65 923 pixels répartis sur 115 images. À pondération plafonnée identique, la chaîne BGV a marqué 337 052 pixels. Deux positions supplémentaires ont franchi le seuil, l’une dans l’image 22 273 de l’examen 002-012, l’autre dans l’image 5 903 de l’examen 002-015. Chacune de ces images déclenchait déjà une alerte en clair. L’écart maximal de probabilité entre les deux modèles plafonnés vaut 0,00002828.

Ces quatre patients renseignent sur la fréquence de marquage d’une **image négative** par les modèles figés à leur seuil d’origine. Des images d’un même patient peuvent se ressembler. L’échantillonnage discontinu laisse inconnus la durée des alertes, leur nombre par minute et la réaction d’un endoscopiste. L’[analyse des onze examens positifs du même centre](centre-positif.fr.md) mesure la localisation dans les boîtes annotées. La sensibilité par procédure nécessiterait un suivi temporel complet. Une règle de surface minimale ou de persistance temporelle demanderait un réglage sur d’autres données, puis une nouvelle évaluation indépendante.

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
