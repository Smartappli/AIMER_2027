# Extracting evidence from research PDFs

**English** · [Français](fr/pdf-extraction.md) · [Nederlands](nl/pdf-extraction.md) · [Deutsch](de/pdf-extraction.md)

A searchable PDF and a scan of the same page can require different tools. The workshop uses PDFium to read the text layer and a separate Docling worker to process scans and check the tables cited in reviewed studies. The comparison below tests both tools on the same documents. [Article indexing](knowledge.md#watch-retrieve-and-index-research-pdfs)

## What was measured

Both engines read the same five complete documents, totalling 34 pages. The three published papers use their original pagination. A fourth document contains a synthetic two-hospital Dice table and two short text columns. Rendering that document at 216 dpi produces the fifth, an image-only PDF. All models ran locally on CPU with the network disconnected.

| Document | Reference for checking the output |
| --- | --- |
| The Medical Segmentation Decathlon, 13 pages | Article title and DOI on physical page 1. [Published PDF](https://pmc-oa-opendata.s3.amazonaws.com/PMC9287542.1/PMC9287542.1.pdf#page=1) |
| PraNet, 11 pages | Four mean Dice and mean IoU results for U-Net on ColonDB and U-Net++ on ETIS, table 2 on physical page 7. [arXiv v4](https://arxiv.org/pdf/2006.11392v4#page=7) |
| UNet++, 8 pages | Four IoU results for U-Net, Wide U-Net and UNet++ with and without deep supervision, table 3 on physical page 7. [arXiv v1](https://arxiv.org/pdf/1807.10165v1#page=7) |
| Synthetic native page and its scanned twin | Four model, hospital and Dice combinations per document, plus four words with a defined column reading order. [Fixture and reference values](../imaging/benchmarks/pdf_extraction.py) |

The automated score requires the exact printed decimal on the expected page. The attribution check additionally requires a reader to recover the correct model variant, population, metric and value from the output on that page. It uses the caption, row headings, cohort labels and column order. The review used the complete extracted page. A retrieved 1,200-character passage can contain less context. All reference values were specified before running Docling.

## Findings

| Check | Workshop PDFium | Docling with Tesseract |
| --- | ---: | ---: |
| Title and DOI on the expected page | 2/2 | 2/2 |
| Preselected values attributable on the two published result pages | 8/8 | 8/8 |
| Preselected values attributable on the native synthetic page | 4/4 | 4/4 |
| Preselected values attributable on the scanned twin | 0/4 | 4/4 |
| Synthetic documents with correct two-column reading order | 0/2 | 0/2 |

| CPU cost for the complete 34-page corpus | PDFium 5.15.2 | Docling 2.157.0 |
| --- | ---: | ---: |
| Warm pass, sum of per-document conversion times | 0.474 s | 60.943 s |
| Total wall time, fresh process and two passes | 1.143 s | 134.284 s |
| Peak sampled process-tree RSS over both passes | 160.8 MiB | 3,212.9 MiB |

The measurements used an Intel Core Ultra 7 255H under Linux/WSL2, Python 3.15.2, CPU PyTorch 2.15.0, Heron layout, TableFormer accurate and Tesseract 5.5.0 English OCR. Dependency installation and model downloads preceded timing. Two passes returned identical automated scores. These timings describe one machine. [Machine-readable baseline](../imaging/benchmarks/pdf_extraction_baseline.json)

Docling returned table cells with explicit rows and columns. For example, the UNet++ table retained the difference between **33.45%** IoU without deep supervision and **32.12%** with it for colon polyps. Both values also remained recoverable from PDFium's text. On the scan, PDFium returned an empty page and Docling recovered both model names, both hospitals and all four Dice values. [UNet++ table 3](https://arxiv.org/pdf/1807.10165v1#page=7)

A further inspection identified an error outside the prespecified cells. On the same PraNet page, Docling placed three method names in one cell of table 3 and left the next two method cells empty. The numeric values survived. PDFium kept each of these names adjacent to its figures. Promoting a number based only on the appearance of a structured table could assign another model's result to a recommendation. [PraNet table 3](https://arxiv.org/pdf/2006.11392v4#page=7)

The sample contains three English-language articles and one clean synthetic scan. It measures extraction and attribution on selected pages. No patients, degraded scans, other languages, retrieval rankings or chatbot answers were evaluated. The attribution check had a single reviewer.

## Indexing decision

PDFium publishes native text first. The indexing agent queues individual scanned pages and the precise pages referenced by reviewed metric cells. The Docling worker retrieves the archived bytes by SHA-256, isolates one physical page and runs Tesseract, Heron and TableFormer locally. PostgreSQL records the physical page, printed table number, one-based row and column including headers, reviewed labels, observed caption and verification status. A merged model label or a mismatch leaves the cell flagged for review.

The page worker checked the eleven curated metrics on the original editions of five papers. It confirmed eight, including the two UNet++ cohorts, four PraNet comparisons, ResNet-18 top-1 error and YOLO mAP. In the U-Net electron microscopy table, the extracted third row contained the following method's scores. All three cells were marked for review. The cards retain their original reviewed values and physical coordinates. [U-Net table 1, page 6](https://arxiv.org/pdf/1505.04597v1#page=6)

The native reader allows 40 seconds per document and sets a 768 MiB address-space limit on Linux. The Docling container receives two CPUs and 5 GiB, with a 180-second subprocess deadline per page. Its pinned model weights ship in the image. Docling Graph concerns the subsequent extraction of entities and relationships. [Worker limits](../imaging/workshop_ml/pdf_text.py) · [Docling conversion options](https://docling-project.github.io/docling/usage/advanced_options/) · [Docling Graph](https://docling-project.github.io/docling-graph/)

The standard Docling 2.157.0 distribution also declares `pypdfium2` as a dependency. Switching the application's parser to that distribution would still install PDFium bindings. [Pinned package metadata](https://github.com/docling-project/docling/blob/v2.157.0/pyproject.toml)

## Repeat the comparison

Use an isolated Linux checkout with Python 3.15.2, the workshop's locked CPU imaging environment, a C/C++ toolchain for packages distributed as source, and Tesseract 5.5 with English and orientation data. Save the three exact PDFs linked above as `msd.pdf`, `pranet.pdf` and `unetplusplus.pdf` in a local directory. The harness verifies their hashes. The papers and extracted full texts stay in that directory.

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

Each engine gets a fresh process. The first pass includes model initialization and the second reuses it. The parent samples the resident memory of the process and its descendants every 20 ms, including OCR subprocesses. Shared pages can be counted in more than one process. `run.json` contains per-document times and page scores, `resources.json` records total wall time and sampled peak memory, and `inputs.json` identifies the bytes compared. Use the per-page review files for attribution. [Harness](../imaging/benchmarks/pdf_extraction.py)
