<a id="extracting-evidence-from-research-pdfs"></a>

# Extraire des données issues de la recherche PDFs

[English](../pdf-extraction.md) · **Français** · [Nederlands](../nl/pdf-extraction.md) · [Deutsch](../de/pdf-extraction.md)

L'atelier utilise PDFium pour les passages natifs et un travailleur distinct Docling pour les pages numérisées et les tableaux d'éléments probants examinés. L'évaluation appariée ci-dessous a éclairé cette décision de routage [Indexation des articles](knowledge.md#watch-retrieve-and-index-research-pdfs).

<a id="what-was-measured"></a>

## Ce qui est mesuré

Les deux moteurs lisent les mêmes cinq documents complets, totalisant 34 pages. Les trois articles publiés utilisent leur pagination originale. Un quatrième document contient un tableau synthétique de deux dés hospitaliers et deux petites colonnes de texte. Le rendu de ce document à 216 dpi produit le cinquième, une image seulement PDF. Tous les modèles ont fonctionné localement CPU avec le réseau déconnecté.

| Numéro | Référence pour le contrôle de la sortie |
| --- | --- |
| Le décathlon de segmentation médicale, 13 pages | Article intitulé et DOI page physique 1. [Publié en PDF](https://pmc-oa-opendata.s3.amazonaws.com/PMC9287542.1/PMC9287542.1.pdf#page=1) |
| PraNet, 11 pages | Quatre résultats moyens de dés et de l'IoU pour U-Net sur ColonDB et U-Net++ sur ETIS, tableau 2 sur page physique 7. [arXiv v4](https://arxiv.org/pdf/2006.11392v4#page=7) |
| UNet++, 8 pages | Quatre résultats IoU pour U-Net, Wide U-Net et UNet++ avec et sans supervision profonde, tableau 3 sur page physique 7. [et de l ' article Xiv v1](https://arxiv.org/pdf/1807.10165v1#page=7) |
| Page native synthétique et son jumeau scanné | Quatre combinaisons de modèles, d'hôpitaux et de Dies par document, plus quatre mots avec un ordre défini de lecture en colonne. [Valeurs de montage et valeurs de référence](../../imaging/benchmarks/pdf_extraction.py) |

La note automatisée nécessite la décimale exacte imprimée sur la page attendue. La vérification de l'attribution exige en outre qu'un lecteur récupère la variante, la population, la métrique et la valeur du modèle correct à partir de la sortie sur cette page. Il utilise la légende, les en-têtes de lignes, les étiquettes de cohorte et l'ordre des colonnes. L'examen a utilisé la page extraite complète. Un passage récupéré 1,200-caractère peut contenir moins de contexte. Toutes les valeurs de référence ont été spécifiées avant d'exécuter Docling.

<a id="findings"></a>

## Résultats

| Vérifier | Atelier PDFium | Docling avec Tesseract |
| --- | ---: | ---: |
| Titre et DOI sur la page attendue | 2/2 | 2/2 |
| Valeurs présélectionnées attribuables aux deux pages de résultats publiées | 8/8 | 8/8 |
| Valeurs présélectionnées attribuables sur la page synthétique native | 4/4 | 4/4 |
| Valeurs présélectionnées attribuables au jumeau scanné | 0/4 | 4/4 |
| Documents synthétiques avec ordre de lecture correct à deux colonnes | 0/2 | 0/2 |

| CPU coût pour le corpus complet 34-page | PDFium 5.15.2 | Docling 2.157.0 |
| --- | ---: | ---: |
| Pass chaud, somme des temps de conversion par document | 0.474 s | 60.943 s |
| Temps total du mur, nouveau processus et deux passes | 1.143 s | 134.284 s |
| Arbre-processus échantillonné à pic RSS sur les deux passes | 160.8 MiB | 3,212.9 MiB |

Les mesures ont utilisé un Intel Core Ultra 7 255H sous Linux/WSL2, Python 3.15.2, CPU PyTorch 2.15.0, layout Heron, TableFormer exact et Tesseract 5.5.0 Anglais OCR. L'installation de dépendance et les téléchargements de modèles ont précédé le calendrier. Deux laissez-passer ont retourné des scores automatisés identiques. Ces timings décrivent une machine. [Base de référence lisible par machine](../../imaging/benchmarks/pdf_extraction_baseline.json)

Docling ont retourné des cellules de table avec des lignes et des colonnes explicites. Par exemple, le tableau UNet++ a conservé la différence entre **33.45%** IoU sans surveillance profonde et **32.12%** avec lui pour les polypes colon. Les deux valeurs sont également restées récupérables à partir du texte PDFium. Sur le scan, PDFium a retourné une page vide et Docling a récupéré les deux noms de modèles, les hôpitaux et les quatre valeurs de Dice [UNet++ tableau 3](https://arxiv.org/pdf/1807.10165v1#page=7).

Une autre inspection a permis de déceler une erreur à l'extérieur des cellules prédéfinies. Sur la même page de PraNet Docling, trois noms de méthode ont été placés dans une cellule du tableau 3 et les deux cellules de méthode suivantes ont été vides. Les valeurs numériques ont survécu. PDFium a conservé chacun de ces noms à côté de ses chiffres. La promotion d'un nombre basé uniquement sur l'apparence d'une table structurée pourrait attribuer le résultat d'un autre modèle à une recommandation [Tableau 3](https://arxiv.org/pdf/2006.11392v4#page=7).

L'échantillon contient trois articles de langue anglaise et un scan synthétique propre. Il mesure l'extraction et l'attribution sur des pages sélectionnées. Aucun patient, scans dégradés, autres langues, classements de récupération ou réponses chatbot n'ont été évalués. La vérification de l'attribution comportait un seul examinateur.

<a id="indexing-decision"></a>

## Décision d'indexation

PDFium publie d'abord le texte natif. L'agent d'indexation file d'attente des pages numérisées individuelles et des pages précises référencées par les cellules métriques examinées. Le Docling travailleur récupère les octets archivés par SHA-256, isole une page physique et lance Tesseract, Heron et TableFormer localement. PostgreSQL enregistre la page physique, le numéro de tableau imprimé, une ligne et une colonne, y compris les en-têtes, les étiquettes révisées, la légende observée et l'état de vérification. Une étiquette de modèle fusionnée ou une inadéquation laisse la cellule indiquée pour examen.

L'ouvrier de page a vérifié les onze mesures curées sur les éditions originales de cinq documents. Il a confirmé huit, dont les deux cohortes UNet++, quatre comparaisons PraNet, l'erreur ResNet-18 top-1 et YOLO mAP. Dans le tableau de microscopie électronique U-Net, la troisième ligne extraite contenait les scores de la méthode suivante. Les trois cellules ont été notées aux fins d'examen. Les cartes conservent leurs valeurs révisées originales et leurs coordonnées physiques [Tableau 1, page 6](https://arxiv.org/pdf/1505.04597v1#page=6).

Le lecteur natif permet 40 secondes par document et définit une limite d'adresse MIB 768 sur Linux. Le conteneur Docling reçoit deux CPUs et 5 GiB, avec une date limite de sous-processus 180-seconde par page. Son modèle épinglé poids navire dans l'image. Docling Graphique concernant l'extraction ultérieure d'entités et de relations [Limites pour les travailleurs](../../imaging/workshop_ml/pdf_text.py) · [Options de conversion du docling](https://docling-project.github.io/docling/usage/advanced_options/) · [Graphique de docuration](https://docling-project.github.io/docling-graph/)

La distribution standard Docling 2.157.0 déclare également `pypdfium2` comme une dépendance. Le passage de l'analyseur de l'application à cette distribution continuerait d'installer des liaisons PDFium. [Métadonnées du paquet pinné](https://github.com/docling-project/docling/blob/v2.157.0/pyproject.toml)

<a id="repeat-the-comparison"></a>

## Répéter la comparaison

Utilisez une commande Linux isolée avec Python 3.15.2, l'environnement d'imagerie verrouillé CPU de l'atelier, une chaîne d'outils C/C++ pour les paquets distribués comme source, et Tesseract 5.5 avec des données en anglais et d'orientation. Enregistrer les trois PDFs exacts liés ci-dessus comme `msd.pdf`, `pranet.pdf` et `unetplusplus.pdf` dans un répertoire local. Le harnais vérifie leurs haches. Les papiers et les textes extraits restent dans ce répertoire.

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

Chaque moteur obtient un nouveau processus. Le premier passe comprend l'initialisation du modèle et le deuxième la réutilise. Le parent échantillonne la mémoire résidente du procédé et ses descendants tous les 20 ms, y compris OCR sous-processus. Les pages partagées peuvent être comptées dans plus d'un processus `run.json` contient les temps et les scores par document, `resources.json` enregistre le temps mural total et la mémoire de pointe échantillonnée, et `inputs.json` identifie les octets comparés. Utilisez les fichiers d'examen par page pour l'attribution. [Attaque](../../imaging/benchmarks/pdf_extraction.py)
