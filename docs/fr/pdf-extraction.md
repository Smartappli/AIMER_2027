<a id="extracting-evidence-from-research-pdfs"></a>

# Extraire et vérifier les résultats publiés dans des PDF

[English](../pdf-extraction.md) · **Français** · [Nederlands](../nl/pdf-extraction.md) · [Deutsch](../de/pdf-extraction.md)

Un PDF contenant du texte et une copie numérisée de la même page peuvent nécessiter des outils différents. L’atelier utilise PDFium pour lire le texte natif. Un processus Docling distinct traite les pages numérisées et vérifie les tableaux cités dans les études relues. La comparaison ci-dessous porte sur les mêmes documents pour les deux outils. [Indexation des articles](knowledge.md#watch-retrieve-and-index-research-pdfs).

<a id="what-was-measured"></a>

## Protocole de comparaison

Les deux moteurs lisent les mêmes cinq documents complets, totalisant 34 pages. Les trois articles publiés utilisent leur pagination originale. Un quatrième document contient un tableau synthétique de deux dés hospitaliers et deux petites colonnes de texte. Le rendu de ce document à 216 dpi produit le cinquième, une image seulement PDF. Tous les modèles ont fonctionné localement CPU avec le réseau déconnecté.

| Document | Référence utilisée pour vérifier l’extraction |
| --- | --- |
| *The Medical Segmentation Decathlon*, 13 pages | Titre de l’article et DOI sur la première page physique du PDF. [Publié en PDF](https://pmc-oa-opendata.s3.amazonaws.com/PMC9287542.1/PMC9287542.1.pdf#page=1) |
| PraNet, 11 pages | Quatre résultats de Dice moyen et d’IoU moyenne pour U-Net sur ColonDB et U-Net++ sur ETIS, dans le tableau 2 de la page physique 7. [arXiv v4](https://arxiv.org/pdf/2006.11392v4#page=7) |
| UNet++, 8 pages | Quatre résultats d’IoU pour U-Net, Wide U-Net et UNet++ avec ou sans supervision profonde, dans le tableau 3 de la page physique 7. [et de l ' article Xiv v1](https://arxiv.org/pdf/1807.10165v1#page=7) |
| Page native synthétique et son jumeau scanné | Quatre combinaisons de modèles, d'hôpitaux et de Dies par document, plus quatre mots avec un ordre défini de lecture en colonne. [Valeurs de montage et valeurs de référence](../../imaging/benchmarks/pdf_extraction.py) |

Le contrôle automatique recherche la valeur décimale exacte à la page attendue. Pour vérifier l’attribution, le lecteur doit aussi retrouver, sur cette même page, la variante du modèle, la population, la métrique et sa valeur. Il s’appuie sur la légende, les intitulés de ligne, les noms des cohortes et l’ordre des colonnes. La vérification a porté sur toute la page extraite. Un passage de 1 200 caractères peut offrir moins de contexte. Les valeurs de référence ont été fixées avant l’exécution de Docling.

<a id="findings"></a>

## Résultats

| Contrôle | PDFium dans l’atelier | Docling avec Tesseract |
| --- | ---: | ---: |
| Titre et DOI sur la page attendue | 2/2 | 2/2 |
| Valeurs présélectionnées attribuables aux deux pages de résultats publiées | 8/8 | 8/8 |
| Valeurs présélectionnées attribuables sur la page synthétique native | 4/4 | 4/4 |
| Valeurs présélectionnées attribuables au jumeau scanné | 0/4 | 4/4 |
| Documents synthétiques avec ordre de lecture correct à deux colonnes | 0/2 | 0/2 |

| Coût de traitement sur CPU pour les 34 pages | PDFium 5.15.2 | Docling 2.157.0 |
| --- | ---: | ---: |
| Passage à chaud, somme des durées de conversion par document | 0,474 s | 60,943 s |
| Durée totale écoulée pour un nouveau processus et deux passages | 1,143 s | 134,284 s |
| Pic observé de mémoire résidente de l’arbre de processus pendant les deux passages | 160,8 Mio | 3 212,9 Mio |

Les mesures ont utilisé un Intel Core Ultra 7 255H sous Linux/WSL2, Python 3.15.2, CPU PyTorch 2.15.0, layout Heron, TableFormer exact et Tesseract 5.5.0 Anglais OCR. L'installation de dépendance et les téléchargements de modèles ont précédé le calendrier. Deux laissez-passer ont retourné des scores automatisés identiques. Ces timings décrivent une machine. [Base de référence lisible par machine](../../imaging/benchmarks/pdf_extraction_baseline.json)

Docling a restitué des cellules avec leur ligne et leur colonne. Dans le tableau d’UNet++, on retrouve par exemple l’IoU de **33,45 %** sans supervision profonde et de **32,12 %** avec supervision profonde pour les polypes du côlon. Le texte extrait par PDFium permet aussi de retrouver ces valeurs. Sur la page numérisée, PDFium a renvoyé un résultat vide. Docling a retrouvé les deux modèles, les deux hôpitaux et les quatre valeurs de Dice. [UNet++ tableau 3](https://arxiv.org/pdf/1807.10165v1#page=7).

Une autre inspection a permis de déceler une erreur à l'extérieur des cellules prédéfinies. Sur la même page de PraNet Docling, trois noms de méthode ont été placés dans une cellule du tableau 3 et les deux cellules de méthode suivantes ont été vides. Les valeurs numériques ont survécu. PDFium a conservé chacun de ces noms à côté de ses chiffres. La promotion d'un nombre basé uniquement sur l'apparence d'une table structurée pourrait attribuer le résultat d'un autre modèle à une recommandation [Tableau 3](https://arxiv.org/pdf/2006.11392v4#page=7).

L'échantillon contient trois articles de langue anglaise et un scan synthétique propre. Il mesure l'extraction et l'attribution sur des pages sélectionnées. Aucun patient, scans dégradés, autres langues, classements de récupération ou réponses chatbot n'ont été évalués. La vérification de l'attribution comportait un seul examinateur.

<a id="indexing-decision"></a>

## Décision d'indexation

PDFium publie d’abord le texte natif. L’indexeur met en file d’attente les pages numérisées et les pages précises citées pour les mesures relues. Docling retrouve dans l’archive le PDF dont l’empreinte SHA-256 correspond, isole la page physique et exécute localement Tesseract, Heron et TableFormer. PostgreSQL conserve la page physique, le numéro imprimé du tableau, la ligne et la colonne numérotées à partir de 1 en incluant les en-têtes, les libellés relus, la légende observée et le statut de vérification. Une cellule reste à examiner si le nom du modèle a été fusionné avec un autre ou si les données divergent.

Le processus de vérification a contrôlé onze mesures tirées des éditions originales de cinq articles. Il en a confirmé huit, dont les deux cohortes d’UNet++, quatre comparaisons de PraNet, l’erreur top-1 de ResNet-18 et la mAP de YOLO. Dans le tableau de microscopie électronique d’U-Net, la troisième ligne extraite contenait les scores de la méthode suivante. Les trois cellules ont été signalées pour examen. Les fiches conservent les valeurs relues et leurs coordonnées d’origine. [Tableau 1, page 6](https://arxiv.org/pdf/1505.04597v1#page=6).

Le lecteur natif dispose de 40 secondes par document. Sous Linux, son espace d’adressage est limité à 768 Mio. Le conteneur Docling reçoit deux CPU et 5 Gio de mémoire. Le sous-processus est limité à 180 secondes par page. Les poids des modèles sont fournis à une version déterminée dans l’image du conteneur. Docling Graph intervient plus tard pour extraire les entités et leurs relations. [Limites pour les travailleurs](../../imaging/workshop_ml/pdf_text.py) · [Options de conversion du docling](https://docling-project.github.io/docling/usage/advanced_options/) · [Graphique de docuration](https://docling-project.github.io/docling-graph/)

La distribution standard Docling 2.157.0 déclare également `pypdfium2` comme une dépendance. Le passage de l'analyseur de l'application à cette distribution continuerait d'installer des liaisons PDFium. [Métadonnées du paquet pinné](https://github.com/docling-project/docling/blob/v2.157.0/pyproject.toml)

<a id="repeat-the-comparison"></a>

## Répéter la comparaison

Utilisez une copie isolée du dépôt sous Linux, Python 3.15.2 et l’environnement CPU verrouillé de l’atelier d’imagerie. Prévoyez une chaîne de compilation C/C++ pour les paquets distribués en source ainsi que Tesseract 5.5 avec les données anglaises et celles de détection d’orientation. Placez les trois PDF des éditions exactes indiquées plus haut dans un dossier local sous les noms `msd.pdf`, `pranet.pdf` et `unetplusplus.pdf`. Le programme vérifie leurs empreintes. Les articles et le texte intégral extrait restent dans ce dossier.

```sh
cd imaging
uv sync --locked --extra rag
uv pip install --python .venv/bin/python 'docling==2.157.0'
export DOCLING_ARTIFACTS_PATH="$PWD/reports/docling-models"
.venv/bin/hf download docling-project/docling-layout-heron model.safetensors config.json preprocessor_config.json \
  --revision 8f39ad3c0b4c58e9c2d2c84a38465abf757272d8 --local-dir "$DOCLING_ARTIFACTS_PATH/docling-project--docling-layout-heron"
.venv/bin/hf download docling-project/docling-models model_artifacts/tableformer/accurate/tableformer_accurate.safetensors model_artifacts/tableformer/accurate/tm_config.json \
  --revision fc0f2d45e2218ea24bce5045f58a389aed16dc23 --local-dir "$DOCLING_ARTIFACTS_PATH/docling-project--docling-models"
export HF_HUB_OFFLINE=1 OMP_NUM_THREADS=2 OMP_THREAD_LIMIT=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
.venv/bin/python -m benchmarks.pdf_extraction prepare /path/to/papers
.venv/bin/python -m benchmarks.pdf_extraction run /path/to/papers --repeats 2
```

Chaque moteur démarre dans un nouveau processus. Le premier passage inclut l’initialisation du modèle, que le deuxième passage réutilise. Toutes les 20 ms, le processus parent relève la mémoire résidente du processus et de ses descendants, y compris ceux de l’OCR. Une page de mémoire partagée peut apparaître dans les relevés de plusieurs processus. `run.json` contient les durées par document et les scores par page, `resources.json` la durée totale et le pic de mémoire observé, et `inputs.json` les empreintes des fichiers comparés. Consultez les fichiers de vérification par page pour attribuer les résultats. [Attaque](../../imaging/benchmarks/pdf_extraction.py)
