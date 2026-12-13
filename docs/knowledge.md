# Scientific search and the Athena vocabulary

**English** · [Français](fr/knowledge.md) · [Nederlands](nl/knowledge.md) · [Deutsch](de/knowledge.md)

When you ask which model fits a study, the workshop searches public papers and follows the catalogue’s documented links to installed timm, SMP and Ultralytics models. The knowledge service keeps titles, abstracts, identifiers, attribution, reuse information, models and citation scopes in its own PostgreSQL 19 database. Qdrant stores a UUID and dense vector for each publication. Neo4j Community stores the links between publications and terminology for local GraphRAG. Institutional records and medical objects use separate stores.

## Choosing models for a study

Open **Scientific catalogue** and describe what you want to measure. Select the task, image format and available annotations. For example, enter *Which models could segment colorectal polyps on colonoscopy images?*, select segmentation, 2D and pixel masks, and optionally approve `polyp segmentation colonoscopy` for public literature discovery. A model identifier is optional.

**Models to compare** shows up to three candidates with a reviewed study for the exact catalogue model. For the example above, both U-Net and U-Net++ have separate cards for ASU–Mayo and CVC-ColonDB. Open **Study evidence** to see the source passages, table coordinates and details missing from the reviewed passages, including patient counts and annotation review procedures. The ASU–Mayo cards give the original U-Net baseline and the two UNet++ supervision settings. The CVC-ColonDB cards describe testing on a separate dataset and flag that patient overlap and hospital-level independence are undocumented in the cited passages. [ASU–Mayo, Table 3](https://arxiv.org/pdf/1807.10165v1#page=7) · [CVC-ColonDB, Table 2](https://arxiv.org/pdf/2006.11392v4#page=7)

The reading perspective changes the follow-up question and highlights one field from the same study. Physicians see the population, researchers see the external validation, and data analysts see the reported metrics. The study-team view highlights annotations. The complete evidence card remains available in each view. Classification studies on ImageNet and detection studies on PASCAL VOC carry their original population labels.

| Stage | What the workshop supplies |
| --- | --- |
| Clarify the task | Questions in English, French, Dutch or German check whether pixel masks, image labels or per-instance boxes or polygons are available. An unknown annotation type yields a provisional shortlist. An incompatible type yields a clarification. |
| Retrieve studies | Local search accepts the full research question. PubMed searches approved terms in titles and abstracts. arXiv searches them in abstracts. Each agent can broaden an empty result once. Privately scoped sources use their own access-controlled passage search. |
| Compare candidates | The optional local generator uses a task-specific comparison prompt with supplied public records. The server verifies cited identifiers. A shortlist entry requires a model-bound, reviewed study. The adviser checks whether the requested annotation type fits the task. It looks for recognised subject terms in the study title, reported annotations and population taken together. Open the study card to check both the population and the annotations yourself. A term can appear only in the title or annotation text, and a candidate can have an undocumented annotation field. Unrecognised topics and unmatched populations can still return bibliography for investigation. |

The presentations share one evidence policy. A paper found in a user’s live search appears in that response. The separate background watch builds the indexed reading list from its configured topics. A reviewed model–study link is required before its findings can support a candidate. The registry contains eight reviewed model–study pairs across four models and five papers. The shortlist expresses suitability for a research comparison. Its order does not establish superiority on a new cohort.

### Read the public search results

Open **Search strategy** beneath a provider to see the initial expression, any broader attempt, the provider’s filters and the outcome of each attempt. A successful response may come from the cache. An empty selection means the portal has no records to display from that attempt. A busy source or an unavailable response has no result count. For a successful PubMed search, **Continue this search in PubMed** opens the recorded public expression using PubMed’s documented search URL. [PubMed Help, Get a permalink](https://pubmed.ncbi.nlm.nih.gov/help/#get-permalink)

Each search attempt requests up to four records from a provider and may display fewer after metadata checks and deduplication. Use the displayed count to describe the portal selection. Showing each provider’s exact search expression follows PRISMA-S item 8. To report a systematic search, obtain the total number of records identified for each source as recommended in PRISMA-S item 15. The arXiv API distinguishes its total matches from the number of records on the returned page. [PRISMA-S, items 8 and 15](https://doi.org/10.1186/s13643-020-01542-z) · [arXiv API User’s Manual, §3.3.1](https://info.arxiv.org/help/api/user-manual.html#331-feed-metadata)

### Compare results from the same study

Search for `unet` in the segmentation catalogue. When two models have reviewed values in the same column of a published table for the same study, the results include a comparison. The table keeps the authors’ metric and model variants. Use the link in the table caption to open the source page, then open the study card for population and validation details. ASU–Mayo reports IoU as a percentage. CVC-ColonDB reports mean Dice and mean IoU separately. [ASU–Mayo, Table 3](https://arxiv.org/pdf/1807.10165v1#page=7) · [CVC-ColonDB, Table 2](https://arxiv.org/pdf/2006.11392v4#page=7)

When a question specifies a metric and external validation, the comparison includes only that metric from studies selected for the question.

### Profile the input data on site

For a first run, choose **Download a fictional input profile (JSON)**. Attach the file and check it with **Segmentation** selected. The report shows one mask for two training images. The validation case has no pseudonym, so its overlap with the training set cannot be assessed.

Coverage gives the number of images with the expected annotation out of all images profiled. For counting, it refers to images with instance annotations. For version 2 and 3 profiles, dimensions and coverage describe the training set. Mixed formats, misaligned segmentation masks and missing annotations can appear together.

Choose **Check profile without searching** before entering your search text. The portal displays the report and keeps your selections. To search afterwards, select the profile again and re-enter any keywords or model name. If a private knowledge base is selected, enter its private question and choose **Search**.

The form accepts one aggregate JSON profile, version 1, 2 or 3, up to 4,096 bytes. If the file is rejected, the message beside the file picker explains how to correct it. Valid structured choices stay selected while you replace the file.

Prepare a local manifest with a `cases` list. Each case has a relative `image` path and optionally a `mask`, an image-level `label`, or a `planes` list of reference boxes in the [counting benchmark format](benchmark.md#evaluate-a-private-dataset). Run this command in the imaging environment and attach the resulting JSON to the scientific catalogue form.

```sh
uv run --locked python -m workshop_ml.input_profile /site/study/manifest.json > input-profile.json
```

The site profiler measures image counts, format, ranges of width, height and slice count, annotation coverage and image–mask grid alignment. It uses the same image readers and alignment check as segmentation training. The uploaded summary accepts only the versioned schema and numeric aggregates. The portal sends the derived image format, annotation category and review status to the catalogue. A mixed format, incomplete reference labels or misaligned masks prompts a data review before suggesting training candidates. Class names, paths, pixels and DICOM identifiers stay on site. Label correctness and cohort independence require separate assessment.

#### Compare declared patient groups before modelling

Use a separate manifest for each partition. Give each case a local text pseudonym in the `patient` field. Use the same pseudonym for the same person across all compared files. Supply either or both optional manifests.

```sh
uv run --locked python -m workshop_ml.input_profile /site/train/manifest.json --validation-manifest /site/validation/manifest.json --test-manifest /site/test/manifest.json > input-profile.json
```

Only the training images contribute to the existing format and annotation profile. For every supplied partition, the version 2 report adds the number of cases, distinct supplied pseudonyms and cases without a pseudonym. For each pair it counts the pseudonyms present in both. The catalogue displays these aggregates locally. Version 1 profiles remain readable.

Add `--compare-files` to the command with separate manifests to generate a version 3 profile. The tool reads the full image files locally and counts distinct SHA-256 digests shared by each pair of partitions. Only counts appear in `file_overlaps`. Check any copies before evaluating a model. Zero means no exact copy was found. Re-encoding can hide a copy. Earlier profiles leave this check unassessed.

To check for matching pixels even when file metadata differ, add `--compare-pixels /site/review/pixels.json` to the command with separate manifests. Use a new file in an existing local directory. `pixel_overlaps` counts distinct decoded arrays shared by each pair of partitions. Keep this report on site. The profile on standard output is unchanged. Decoding all images takes time. Different views, crops or lossy encodings can escape this check. [Method and limits (French)](plans/decisions-atelier.fr.md)

If a copy may have been rotated or mirrored, use `--compare-pixels /site/review/pixels.json --compare-orientations`. The local report switches to version 2. `orientation_overlaps` counts each shared image once across the original, quarter turns and reflections. For a volume the same transformation must match every slice in order. If both partitions contain an image and its distinct mirror, `pixel_overlaps` counts two and `orientation_overlaps` counts one. Do not add these counts. The extra check scans the pixels eight times.

For example, two training images from patient `A` and one test image from `A` yield one shared pseudonym. A blank or absent pseudonym leaves the corresponding case unassessed. Matching is case-sensitive and ignores surrounding whitespace. Different pseudonyms for one person can hide overlap. This check compares declarations and does not establish cohort independence or create partitions. CLAIM asks authors to state the level at which data partitions are disjoint. [CLAIM 2024, item 20](https://rsna.github.io/claim/item-20.html)

**Stop an automated run for review**

With a validation or test manifest, add `--fail-on-overlap` to stop on a shared patient pseudonym or an image match from a comparison you enabled. Add `--require-pseudonyms` to stop on any missing or blank pseudonym. You can use either option on its own. For example, to check both pseudonyms and exact file copies, run the following command from `imaging/`.

```sh
uv run --locked python -m workshop_ml.input_profile /site/train/manifest.json --test-manifest /site/test/manifest.json --compare-files --fail-on-overlap --require-pseudonyms > input-profile.json
```

Run the next step only on exit code `0`. Code `3` means at least one requested condition failed. The JSON profile and any requested local pixel report are still written. Standard error names the affected partitions and checks. Other nonzero codes indicate an error. A successful check cannot establish patient independence.

**Compare images from two periods locally**

From `imaging/`, compare two cohorts with distinct patient pseudonyms. Include `image` and `patient` in each case. Use the same acquisition modality and intensity scale.

```sh
uv run --locked python -m workshop_ml.image_drift /site/reference/manifest.json /site/current/manifest.json
```

The local JSON report gives each patient equal weight. For each channel, it compares image intensity and contrast before model normalization. `change` gives the current mean minus the reference mean. `wasserstein` can reveal differences even when the means agree. Keep the report on site. Assess model performance separately. [Method and worked example in French](plans/derive-imagerie.fr.md)

For automated review, set `--min-patients` per cohort, `--max-intensity-w1` or `--max-contrast-w1` per channel. Each limit is optional. Agree on limits locally before evaluating the current period. The command writes the report and exits with code `3` for any unmet limit listed in `review.outside_limits`. Code `2` means the input or arguments could not be used. Code `0` only covers the requested checks.

Add `--by-site-device` to compare each site and each device within that site. Each case must include `site` and `device` aliases such as `north` and `scope1`. Keep these names stable and free of identifiers. They appear in the local report. A `null` device marks the site total. Groups missing from one period or using incompatible layouts remain visible. With limits enabled they trigger review even if the site average is stable.

To assess binary segmentation on the same groups, add `--with-segmentation` to `--by-site-device`. Supply matching `checkpoint_sha256` and `protocol_sha256` fields at the top of each manifest and a `mask` and `prediction` file for each case. The command checks the declared identifiers. It reports positive-case Dice, the fraction of positives with no overlap and the fraction of negatives with a false alarm. Set `--max-dice-drop`, `--max-no-overlap-rise` or `--max-fp-rise` in absolute units from 0 to 1. An unavailable change is `null` and requires review when its limit is active. `--min-patients` also checks both reference classes separately.

[Eight puzzles with synthetic images](drift-lab.md). Two cameras change in opposite directions and the site score stays put. Can you spot which one needs attention?

## Watch, retrieve and index research PDFs

PDFium indexes native text first. Docling handles suspected scans and the tables cited by study evidence cards. [PDF extraction evaluation](pdf-extraction.md)

The optional `literature-watch` service maintains a shared library of reusable scientific PDFs. It runs once at startup and then daily by default. Configure `LITERATURE_OBJECT_ACCESS_KEY` and `LITERATURE_OBJECT_SECRET_KEY` for the dedicated RustFS service. Set `UNPAYWALL_EMAIL` to an institutional contact to enable DOI fallback. The portal uses its own membership check to serve archived PDFs.

Set `LITERATURE_SOURCES` in `.env` to choose public sources. The default is `arxiv,pubmed`. To enable all five search providers and Crossref update checks, set `LITERATURE_SOURCES=arxiv,pubmed,europepmc,doaj,openalex,crossref`.

Europe PMC searches biomedical journal articles. DOAJ searches article records from open-access journals with published review policies. OpenAlex covers journals across disciplines and can use an optional `OPENALEX_API_KEY`. Results identify journal articles, articles indexed in DOAJ and publications flagged as retracted by OpenAlex. To confirm peer review for a specific paper, check its publication type and the journal’s editorial record. [Europe PMC](https://europepmc.org/RestfulWebService) · [DOAJ inclusion criteria](https://doaj.org/apply/guide/) · [OpenAlex](https://help.openalex.org/data/works/attributes/)

With arXiv enabled, the watch rechecks tracked arXiv IDs even when they no longer appear in keyword results. A newer revision enters the PDF acquisition queue. With Crossref enabled, the watch checks tracked DOIs for reported corrections and retractions. The shared library downloads a PDF only when the source provides a copy under an accepted license. [Crossref updates](https://www.crossref.org/documentation/crossmark/)

```sh
docker compose --profile literature-watch up -d --build knowledge knowledge-rustfs literature-watch document-indexer
docker compose logs literature-watch document-indexer
```

| Agent | Input and handoff |
| --- | --- |
| Literature watch | Queues the catalogue’s arXiv, PubMed and DOI references by identifier. Topic searches add up to four recent results per enabled provider and public topic. The default topics cover segmentation, classification and counting. |
| Article retrieval | Checks versioned arXiv license metadata or resolves a PMID to the official PMC Open Data dataset. A DOI can locate additional open copies through Unpaywall. The agent fetches PDF bytes over HTTPS, stores them under their SHA-256 digest in RustFS, and records the source URL and license evidence. |
| Article indexing | Reads the stored bytes, verifies the digest and extracts text in a bounded subprocess. PostgreSQL stores passages with page numbers. Qdrant indexes passage vectors under the active catalogue projection. Catalogue rebuilds make previously indexed documents eligible for reindexing. |
| Docling page processing | Chooses only queued pages from the native index. Tesseract recovers text on raster pages. The table reader checks the printed table number, metric value, model row, column heading and any cohort label against the reviewed edition. A failed page can retry independently. |

Open **Study evidence → Reported metrics** to inspect the physical page, printed table number, row and column for each metric. Coordinates start at one and include header rows. The cell links to the original page. A Docling confirmation requires an exact match to the reviewed edition's SHA-256 and table coordinates. Ambiguous cells retain their reviewed citation and receive a review flag. Ordinary OCR passages are marked in the research PDF results.

The watch also queues the reviewed publication IDs for licensed acquisition. For an authorized local copy of a reviewed edition, the following command checks its tables and saves only the metric observations in PostgreSQL. The local PDF stays outside the shared full-text archive.

```sh
docker compose --profile literature-watch run --rm -v "/site/papers:/papers:ro" document-indexer \
  python -m workshop_ml.pdf_enrichment --evidence-pdf /papers/article.pdf
```

The worker image includes English, French, Dutch and German OCR data. Set `DOCLING_OCR_LANGUAGES` to a comma-separated subset of `eng,fra,nld,deu`. Existing native and textless records are revisited on the next indexing cycle. `kb.pdf_enrichment` tracks each pending page and its most recent error. `kb.metric_extraction` records each cell check by document digest and coordinates. [Reviewed metric definitions](../imaging/evidence/study-cards.json)

Set `LITERATURE_WATCH_TOPICS` to comma-separated public keywords and `LITERATURE_WATCH_INTERVAL` to seconds. Search is bounded recent-result monitoring. Run a single cycle with `docker compose --profile literature-watch run --rm literature-watch python -m workshop_ml.literature_watch --topic "polyp segmentation" --limit 4`. `LITERATURE_LIVE=0` pauses acquisition. Already indexed passages remain searchable locally.

To index the existing public catalogue without a topic search, run `docker compose --profile literature-watch run --rm literature-watch python -m workshop_ml.literature_watch --catalog-only --limit 4`. Each run attempts up to four downloads and indexes up to four eligible PDFs. Subsequent runs resume the queue and reuse stored PDFs. The service checks the license of the latest numbered PMC edition before acquiring it.

The automatic shared-library policy accepts CC0, CC BY and CC BY-SA copies. The resolver validates HTTPS destinations and redirects against configured scholarly hosts. Add an institutional repository host through `LITERATURE_PDF_HOSTS` when needed. A publisher login page or an unresolved DOI leaves the article awaiting access. The service retries missing copies after seven days and transient failures after one hour when the next cycle runs. Each worker locks one queue row at a time. The queue retains its handoff between restarts. [arXiv licensing](https://info.arxiv.org/help/license/index.html) · [PMC distribution and licenses](https://pmc.ncbi.nlm.nih.gov/tools/pmcaws/) · [Unpaywall DOI service](https://unpaywall.org/products/api)

For a question with matching PDF passages, the catalogue can generate a synthesis. Each statement links to the physical page of the archived file and includes the supporting excerpt. The citation displays the publisher’s version when available, or the file’s SHA-256 digest. If generation is unavailable, the catalogue displays the retrieved excerpts.

In the catalogue, search for a subject and open **Passages from the research PDF library**. Each excerpt shows its source page and a link to the archived PDF. Verify the study design before curating a model–study card. PDF keywords alone never establish an annotation method, a performance metric or external validation for a model. A PDF with no extractable text is marked `no_text`. Back up the RustFS bucket, PostgreSQL and Qdrant together. Operators can inspect progress in PostgreSQL.

```sql
SELECT status, count(*) FROM kb.literature_watch GROUP BY status ORDER BY status;
SELECT pid, doi, license, sha256, indexed_at, last_error FROM kb.literature_watch ORDER BY seen_at DESC LIMIT 20;
```

## Workspace knowledge bases

If a settings change is rejected, the panel stays open. Use the links in the error summary to reach the affected fields, correct them and save again. The previously saved access permissions apply while you make corrections.

Under **Research sources**, choose a format and select **Filter sources** to browse the current text notes or PDF editions. Each page shows up to 20 sources in title order, with the document ID resolving ties. Previous and next links preserve the chosen format. Browsing uses titles, identifiers and PDF version numbers. Private questions are submitted separately in the search form. The GOV.UK Design System recommends previous and next links for navigating a series of pages. [GOV.UK Design System, Pagination](https://design-system.service.gov.uk/components/pagination/)

Sign in on the hospital or team subdomain that owns the base. Open **Scientific catalogue → Workspace knowledge bases** and choose who should be able to read it. Membership and permissions are independent in each workspace.

| Visibility | Who can create and manage it? | Who can read and search it? |
| --- | --- | --- |
| **Personal** | Any member, for their own use | The creator |
| **Group** | Any member, who then manages the sources and reader list | The creator and the active members they select |
| **Entire workspace** | The current workspace owner | All members of that workspace |

You can also upload a PDF with searchable text (up to 24 MiB) to a workspace base. Replacing it creates a new version. Searches use the current version. Each quoted sentence links to its page in the encrypted original, and earlier citations still open their original version while the reader has access.

Beside a PDF citation, open **Version details** to see whether the cited edition is current or superseded. The history links to the available editions of that PDF in the same knowledge base. Each edition keeps its own page link and SHA-256 digest. The history reads document metadata so browsing it never opens other PDF files. This adapts the W3C guidance on identifying versions and listing their history to private workspace sources. [W3C Best Practice 7](https://www.w3.org/TR/dwbp/#VersioningInfo) · [W3C Best Practice 8](https://www.w3.org/TR/dwbp/#VersionHistory)

To cite a passage from the document view, copy the address of **Passage 2** using your browser’s link menu. The fragment identifies the passage within that edition. For a PDF, **PDF page 5** opens the physical page recorded during extraction. The first physical page counts as page 1. An edition with missing page metadata displays **PDF page unavailable** and keeps the link to the extracted passage. Opening a copied link requires access to the knowledge base. [RFC 3986, § 3.5](https://www.rfc-editor.org/rfc/rfc3986#section-3.5) · [RFC 8118, § 3](https://www.rfc-editor.org/rfc/rfc8118#section-3)

To generate a synthesis inside a workspace base, set `WORKSPACE_SYNTHESIS_URL` to the institution’s Ollama server and `WORKSPACE_SYNTHESIS_MODEL` to a model installed there. The portal uses passages the current reader can open. With the default settings or when the model is unavailable, the answer quotes the selected sentences and links each one to its source.

The same model reviews each claim against its cited passage in isolation and identifies the language of the claim. The portal keeps claims judged supported in the requested language. If none pass review or the server fails, it displays the original sentences and their sources.

1. Name the base and choose its visibility. To grant or revoke group access later, open **Knowledge base settings → Group readers**, change the list and save. The change applies on the reader’s next request, including searches and direct links to citations, even if they are already signed in.
2. Choose **Add research source**. Give the source a non-identifying title and enter up to 16,000 characters of research text you have permission to share. A source can contain up to 64 passages. Before adding the first source, provision the institutional keys used for medical objects. PostgreSQL stores the encrypted text alongside its metadata. The institutional envelope binds each immutable document to its tenant, base and UUID. Copying ciphertext to a different base causes verification to fail. [Encryption and signature verification](architecture.md#how-medical-records-are-encrypted-and-signed)
3. Ask a question inside the base or select the base in the scientific catalogue. Search combines words, character trigrams and, when enabled, BGE-M3 semantic matches using reciprocal rank fusion. The answer quotes up to three sentences from sources you can open. Follow a citation to read the passage in context.
4. Withdraw a source when it should no longer be shared. It disappears immediately from reading, citations and word search. Once pending withdrawals have been processed, you can remove an empty base.

In the research sources list, **Withdraw source** opens a confirmation page showing the base and source title. A withdrawal removes the selected text source or every edition of the selected PDF series in that base. Links to the affected notices, passages and PDFs then stop working. Choose **Cancel** to return to the same inventory page and format or **Confirm withdrawal** to proceed. The portal checks management rights again when the form is submitted. The confirmation follows the W3C guidance for deleting stored records. [WCAG 2.2, criterion 3.3.4](https://www.w3.org/WAI/WCAG22/Understanding/error-prevention-legal-financial-data.html)

### Private search and index recovery

PostgreSQL finds word matches. Qdrant adds keyed character trigrams and, optionally, BGE-M3 embeddings. To enable embeddings, set the portal’s `WORKSPACE_EMBEDDING_URL` to an internal Ollama server with `bge-m3:567m` installed. That server receives the question or the source title and passage. Leave the URL empty to keep word and trigram search. If Qdrant is offline, PostgreSQL still returns word matches.

Qdrant stores opaque source and passage IDs, access scopes and search vectors. The 1,024-dimensional embeddings use a coordinate transformation keyed to each base. Treat these indexes as confidential derived data. After applying migrations, run `python manage.py sync_workspace_knowledge` in the portal to index existing sources and retry pending writes and purges. For recovery, restore the matching database, key registry and vector backups, then run the same command with `--rebuild`. [Scoped retrieval](../website/workspace_search.py) · [Three-hospital isolation and recovery tests](../website/test_workspace_knowledge.py)

## How retrieval works

The [scientific search diagram](architecture.md#scientific-search-and-evidence) shows how the local stores, the two public agents and the optional private generator contribute to an answer.

1. An architecture name resolves directly to the installed model catalogue. For a research topic, PostgreSQL ranks titles and abstracts using full-text search. Qdrant searches the same corpus with cosine similarity. Latent semantic indexing learns a 64-dimensional basis (or fewer dimensions for a small corpus) from those papers. It runs locally and needs no external embedding credentials.
2. With a vocabulary installed, the retriever resolves normalized phrases, synonyms and codes against OMOP. Neo4j executes a parameterized Cypher traversal. A path can follow a direct mention, one immediate SNOMED CT descendant or an active `Maps to` relationship. It then follows the paper’s attributed citation to the model. The response exposes the publication, source and destination codes, relationship and vocabulary release. A mention describes text in a paper. Read its context before interpreting it as evidence.
3. Reciprocal rank fusion combines lexical, vector and graph results. The graph provides a local, inspectable path for entity-centred questions. Global community summaries would address a different question, such as themes across all papers. The current benchmark evaluates retrieval for individual research questions. [Microsoft GraphRAG query modes](https://microsoft.github.io/graphrag/query/overview/) · [Qdrant hybrid search](https://qdrant.tech/documentation/search/hybrid-queries/)
4. The catalogue agent runs alongside one LangChain retrieval agent per enabled topic-search provider. Each public agent can broaden a successful search that returns no publications once. arXiv searches abstracts and PubMed searches titles and abstracts. Each has a 16-second total deadline. The evidence agent checks study findings against the versioned source file. If a topical search lacks reviewed findings, the catalogue searches curated studies and prioritizes verified cards. Public discoveries appear under their provider with canonical links.

The evidence agent marks a catalogue citation when the live search returns the same publication identifier from its provider. This shows how the publication was found. Validation evidence comes from the population and results documented in the study card. A newly discovered paper requires a curated model link before it can support a recommendation.

### Automatic routing for recommendations

The `/recommend` response identifies the selected agent in `route`. The wording and evidence needed for a question determine which route it takes.

| Agent | Example question | What to look for in the answer |
| --- | --- | --- |
| **RAG** (default) | *What studies describe ulcers on colonoscopy?* | Public references and, when available, a model choice supported by a reviewed study. |
| **KAG** | *Which models for polyps have external validation and report Dice?* | The agent resolves the subject through the catalogue and ontology. It checks all requested findings against a single reviewed model–study card. A named metric needs a cited table cell. The answer preserves the study’s own validation wording and includes the bibliography when evidence is insufficient. |
| **CAG** | *How do Dice and IoU differ?* | With Ollama configured, the agent selects cited passages from the versioned methods guide. It covers Dice, IoU, precision and recall in all four portal languages. |

To enable generation for RAG and CAG, install the model on the workshop’s Ollama server with `docker compose exec ollama ollama pull medgemma2:26b` and set `OLLAMA_URL` on the knowledge service. The default model is `medgemma2:26b`. Set `OLLAMA_MODEL` to use another installed model. CAG sends Ollama the public guide as a reusable prefix and the canonical metric names. The portal displays only cited guide passages. `guide.cached_tokens` reports how many prompt tokens Ollama reused, or `null` if Ollama omitted the count. If the generator is unavailable, the request fails or the selected passage is unsupported, the response falls back to RAG and supplies `cag_status`. Retrieval-only searches, blinded comparisons and private workspace searches follow their own paths. [Guide passages](../imaging/evidence/method-guide.json) · [Ollama generation API](https://docs.ollama.com/api/generate)

By default, the knowledge service loads the 26B model in the background at startup and keeps it in memory between requests. The ranker memory-maps the weights and checks readiness by generating one token. On memory-constrained CPU hosts, `OLLAMA_CPU_REPACK=0` can reduce startup overhead. Set `OLLAMA_PRELOAD=0` for on-demand loading.

When RAG cannot match the target to a reviewed study population, the ranker receives a short list of public study populations or paper titles. The catalogue still shows the full references. `no_selection` means the model returned no supported choice. `advice.status=insufficient_evidence` means the reviewed studies do not establish suitability for the requested target.

After a cold start, keep the catalogue page open if it shows `warming`. The portal sends `Prefer: respond-async`. With preloading enabled it waits up to one second for ranking and displays the available bibliography. With JavaScript enabled, the browser checks `/modeles/synthese/` using a signed ticket bound to the user and tenant. If the public results already match what you are reading, the portal confirms they are up to date. When a new public answer is ready, select **Show updated results** to display it. Until then, open cards keep their place. Private results stay on the page. With JavaScript disabled, or after the 300-second ticket expires, repeat the search to check for an update.

The 40-second ranking budget applies to each synchronous API call. Background catalogue ranking has a 90-second limit. Total time to synthesis also includes model loading. If Ollama restarts during the readiness check, the service retries after three seconds, up to twice. A third consecutive failure reports `unavailable`. [Installation, diagnostics and the cold-start test](hospital-installation.md#local-inference)

A synchronous `POST /recommend` with PDF evidence can return the synthesis in its first response even when the model starts cold. After retrieval, the service allows up to 240 seconds to load the model, write the answer and check each claim against its cited passage.

## Verify a running search

Sign in on a hospital subdomain and open **Scientific catalogue**. Select **Segmentation** and enter `polyp segmentation` in **Public research keywords**. To inspect the same response, open a Python shell in the running service with `docker compose -p aimer -f compose.knowledge.yaml exec knowledge python` and enter this example.

```python
import httpx

query = {
    "q": "Which models could segment colorectal polyps on colonoscopy images?",
    "goal": "segmentation", "format": "2d", "annotations": "masks", "audience": "researcher",
    "lang": "en", "public_query": "polyp segmentation colonoscopy",
}
response = httpx.post("http://127.0.0.1:8010/recommend", json=query, timeout=httpx.Timeout(300, connect=5))
response.raise_for_status()
answer = response.json()
print({key: answer[key] for key in ("catalog_status", "vector_status", "graph_status", "generation_status")})
print([(source["source"], source["status"], len(source["publications"])) for source in answer["literature"]])
print(answer["advice"]["status"], [entry["model"] for entry in answer["advice"]["candidates"]])
```

| Response field | Interpretation |
| --- | --- |
| `advice` | `candidates`, `provisional`, `needs_annotations` or `insufficient_evidence`, plus the follow-up question and cited studies. |
| `catalog_status` | `ok` means PostgreSQL answered. The result can contain zero matching models. |
| `vector_status` | `ready` means the dense branch completed. `not_requested` is normal for direct model lookups. When Qdrant is unavailable, the service keeps PostgreSQL results and available ontology paths. |
| `graph_status` | `ready` indicates a published ontology traversal. `no_match` means the vocabulary contained no matching active term. `pending`, `no_vocabulary` and `unavailable` identify separate operational conditions. |
| `literature` | Each queried provider reports `ok`, `busy`, `unavailable` or `local_only`. A search from a private workspace base uses `literature_scope=local` and returns an empty list. A public search can use the default topic for its task. The list is empty when live discovery is disabled or no provider is queried. |
| `generation_status` | `warming` means the model is starting or a background ranking is pending. For RAG, `applied` means a selected model cited a matching publication ID. For CAG, it means the selected guide passage IDs are valid and cover the requested topics. CAG selects guide text, not a model or a publication. For a RAG shortlist, read the study card to check the population and annotations. `no_selection` retains the bibliography after an empty selection. `disabled` means generation is off and `unavailable` means the attempt failed. `not_requested` applies to KAG and requests without rankable candidates. |

Blinded comparisons and benchmark runs require the requested retrieval methods. A Qdrant outage during a topical query prevents the service from creating a reduced comparison under the name of the full method. For telemetry, check the trace independently in your configured Langfuse project. [Trace configuration](observabilite.md#langfuse-traces)

### Export the displayed references

Under a public source, **Download these references (CSL-JSON)** saves the records currently displayed for that source. Import the file into a reference manager such as Zotero. The export keeps date precision, supplied DOIs, PubMed identifiers and recorded retractions. Missing authors and dates are omitted. The file is generated from the response already on screen and works with JavaScript disabled. [CSL-JSON](https://github.com/citation-style-language/schema/blob/master/schemas/input/csl-data.json) · [Zotero](https://www.zotero.org/support/kb/importing_standardized_formats)

arXiv reports the first submission and the date of the retrieved revision separately. Where the source identifies a version, the portal and export link to that version. The export uses the first submission as the issue date. It leaves out the date for older responses with an ambiguous publication field. [arXiv API, § 3.3.2.1](https://info.arxiv.org/help/api/user-manual.html#3321-title-id-published-and-updated)

## Input and output safeguards

The portal sends a CSRF-protected POST to search. The knowledge service validates field names, types, lengths, normalized text and enumerated choices before calling tools or starting tracing. It rejects duplicate keys, oversized requests and recognizable identifiers such as email addresses. Users should enter research descriptors only. Pattern matching cannot establish that clinical free text has been anonymized.

Only phrases composed entirely of approved scientific terms can reach the public literature services. A phrase containing an unknown term stays in local retrieval. Model names and local `q` values stay local. A recommendation with no public keywords can use a predefined public topic for its task. Set `LITERATURE_LIVE=0` for offline operation. For RAG the optional generator selects model and paper identifiers from the retrieved evidence. For CAG it selects passage identifiers from the public guide. The server supplies the displayed guidance and resolves links. Langfuse records stage timings, counts, source status and public identifiers.

## Study evidence

Expand **Study evidence** below a publication to see annotations, population, reported metrics and external validation for that exact model and study. Each reported finding links to a short source passage, publication version and PDF page. It includes separate datasets in the same paper and separate model results on the same dataset. An unreviewed relationship or an undocumented field is marked explicitly. A benchmark on an unseen dataset establishes only the scope described in its source.

Download a reviewed card from its expanded panel in the scientific catalogue. The UTF-8 JSON file contains the English source findings, including missing-field status, cited passages and page links. Metric values preserve the precision of the published table. The SHA-256 digest in the download URL identifies the exported file. The `pdf_sha256` value inside it identifies the source PDF. Keep the file with the protocol if you need to reproduce a citation after a catalogue update.

To curate another study, add its publication version, page locators, short excerpts, exact catalogue model, study identifier and four fields to `imaging/evidence/study-cards.json`. Use `null` for a field missing from the reviewed passages. Rebuild the catalogue with `python -m workshop_ml.catalog` in the knowledge environment. PostgreSQL binds each card to its model and publication and includes it in the catalogue fingerprint. For example, the CVC-ColonDB cards identify the separate U-Net and U-Net++ baseline rows. [PraNet, Table 2](https://arxiv.org/pdf/2006.11392v4#page=7)

## Three-hospital blinded evaluation

In the central Django administration open **Blinded recommendation evaluations**, choose **Add**, enter research keywords and a task, and select three distinct hospitals. A panel freezes up to three candidates per method in one PostgreSQL snapshot. The comparison uses local lexical and vector retrieval for one list, and graph-assisted retrieval with study evidence review for the other. The panel stores the source edition and both candidate lists. Live discoveries and optional generated rankings are excluded from this comparison.

Hospital members open **Scientific catalogue → Blinded recommendation evaluations** on their own subdomain. Each hospital sees A and B in a stable, randomized order. The three assignments include both possible orders. Reviewers see model names, studies and passages. They score relevance and evidence support from 1 to 5. Each hospital and each reviewer can submit once per panel. After the third submission, each participating hospital sees the methods and their mean scores. These scores measure the reviewers’ assessment of the recommendations.

Filter your hospital’s invitations by status and goal. **Open for scoring** shows evaluations awaiting your hospital’s vote. After you submit, **Waiting for other hospitals** identifies evaluations that still need votes. When the status is **Results available**, open the question to see the mean scores, the goal, the date the evaluation was created and the source edition captured at opening. These three statuses make the next action visible from the invitation list. [Harley, Visibility of System Status, Nielsen Norman Group, 2018](https://www.nngroup.com/articles/visibility-system-status/)

After the third submission, choose **Download mean scores (CSV)**. The file `aimer-evaluation-<UUID>.csv` contains one row per method. `panel_id` identifies the evaluation, `method` is the stable code `hybrid` or `multiagent`, and `hospitals` gives the number of submitted ballots (3). `mean_relevance` and `mean_evidence` give the means of the 1–5 scores for relevance and evidence support, rounded to two decimal places. Every hospital receives the same UTF-8 data with comma-separated columns and a decimal point. Keeping the free-text question, identities and individual scores in the portal limits the transfer to the aggregate results. The header and record layout follow the documented CSV format. [RFC 4180, § 2](https://www.rfc-editor.org/rfc/rfc4180#section-2)

To reopen the evaluation from this file, copy its `panel_id` into **Evaluation ID (UUID)** in the invitations list and apply the filters. An invited hospital then sees the link to its own ballot. The evaluation ID also works with the status and goal filters. It is the same persistent UUID for all three hospitals. [RFC 9562](https://www.rfc-editor.org/rfc/rfc9562)

## Import a licensed Athena dump

Use an institutional Athena export that includes SNOMED CT. An administrator with the applicable rights downloads the ZIP to private storage. The import accepts the ZIP as delivered or a directory of extracted TSV files. It streams five OMOP CDM 5.4 vocabulary tables: `VOCABULARY`, `CONCEPT`, `CONCEPT_SYNONYM`, `CONCEPT_RELATIONSHIP` and `CONCEPT_ANCESTOR`. It reads headers, validates the presence of a dated, active SNOMED vocabulary, records its release and SHA-256 fingerprint, and rebuilds the public-paper mentions in one PostgreSQL transaction. An error rolls back the replacement. Additional clinical and vocabulary tables in the export are outside this search schema. Source language identifiers remain in `omop.concept_synonym`. Language coverage depends on the export. [OHDSI CDM 5.4](https://ohdsi.github.io/CommonDataModel/cdm54.html) · [Athena](https://athena.ohdsi.org/) · [SNOMED licensing](https://www.snomed.org/get-snomed)

Supply independent `KNOWLEDGE_DB_PASSWORD`, `KNOWLEDGE_APP_PASSWORD`, `QDRANT_API_KEY` and `NEO4J_PASSWORD` values via the deployment environment. The knowledge services can start independently of the portal. Use the same Compose project name when starting the full workshop.

```sh
docker compose -p aimer -f compose.knowledge.yaml up -d --build knowledge-graph-index
```

The knowledge API, graph indexer, PostgreSQL, Qdrant and Neo4j use the `unless-stopped` restart policy. After a Docker restart, use `docker compose -p aimer -f compose.knowledge.yaml ps` to check their state and repeat the [running search check](#verify-a-running-search) to confirm that the published catalogue and ontology are available.

For a single incoming archive, set `ATHENA_EXPORT_DIR` to an existing directory (for example `D:/OMOP` on Windows). The importer mounts it read-only, waits for one stable ZIP with a readable central directory, validates the input during streaming and exits after importing it. Keep only the intended ZIP in this inbox. Run the same command with `--force-recreate athena-import` for a subsequent release.

```sh
docker compose -p aimer -f compose.knowledge.yaml --profile vocabulary up -d athena-import
docker compose -p aimer -f compose.knowledge.yaml logs -f athena-import
```

To select an explicit file or an extracted directory in the mount, run the importer directly.

```sh
docker compose -p aimer -f compose.knowledge.yaml run --rm athena-import python -m workshop_ml.terminology /athena/vocabulary.zip
docker compose -p aimer -f compose.knowledge.yaml exec knowledge-postgres psql -U aimer_knowledge -c 'SELECT version, imported_at, fingerprint FROM kb.vocabulary_release'
```

Keep the archive and database backups in licensed storage. Size the PostgreSQL data volume for the uncompressed tables, indexes, WAL and temporary space. Container ports are internal. Use a protected network and encrypted connections for cross-host deployment. For a catalogue rebuild, run `python -m workshop_ml.catalog` in the knowledge container. Publication switches to the new Qdrant collection after vector upload and metadata validation. The previous collection stays readable by requests already in progress. Back up PostgreSQL and Qdrant together. Operators can remove superseded or interrupted `aimer_papers_*` collections after confirming the active name in `kb.catalog`, draining readers and verifying a backup.

## Neo4j projection and recovery

The `knowledge-graph-index` service reconciles the catalogue and vocabulary fingerprints once a minute. It publishes only the graph needed by the article corpus. Model, paper and concept nodes have edition-scoped identifiers. `CITES` and `MENTIONS` connect the evidence, and `HAS_CHILD` and `MAPS_TO` support one-hop expansion. Mapping validity dates and active concept checks apply at query time. PostgreSQL supplies names, citation scopes and release information.

```mermaid
flowchart LR
    Model -->|CITES| Paper
    Paper -->|MENTIONS| Concept
    Parent -->|HAS_CHILD| Concept
    Source -->|MAPS_TO| Concept
```

The service writes a new Neo4j edition, verifies each batch, and then publishes its ID in `kb.graph_release`. An interrupted build leaves the last published edition intact. The retriever uses an edition only when both fingerprints match. If it is pending or unavailable, the API reports `graph_status` and continues with PostgreSQL and Qdrant. Direct model lookups do not need the graph. Use `docker compose exec knowledge python -m workshop_ml.graph` to reconcile immediately. Keep Neo4j’s data volume private. A missing Neo4j volume can be regenerated from a restored PostgreSQL catalogue and vocabulary. Old editions can be retired after draining readers and checking `kb.graph_release`. [Neo4j Query API](https://neo4j.com/docs/query-api/current/query/)

## Compare retrieval over time

The imaging CI publishes `benchmark-recherche/run.json` per commit. It contains Recall@5, reciprocal rank, per-query IDs and latency, the corpus fingerprint and the vocabulary release. The integration suite uses five public bibliographic judgments and three fabricated terminology cases for synonym, hierarchy and mapping traversal. Use approved, independent judgments from each institution to assess clinical research use. For an installed catalogue, run a benchmark with your own JSON cases from the imaging directory.

```sh
uv run --locked --extra rag python -m benchmarks.retrieval --cases benchmarks/retrieval_reference.json
```
The `benchmark-knowledge-routing` artifact covers 12 scenarios in English, French, Dutch and German, each repeated three times. It checks the default RAG bibliography and abstention, graph-linked KAG candidates, and cited CAG glossary passages. A second report verifies that four simultaneous requests keep the bibliography available and start one ranking inference. PostgreSQL, Qdrant and Neo4j use isolated test data. A controlled Ollama HTTP response makes these checks reproducible. Measure model loading and generation time on the deployed hardware.

## Updating the timm bibliography

When a dependency pull request changes the timm version, run the following in `imaging/`. Commit the refreshed evidence files on the same branch as the pin and lockfile. The refresh reads the tagged upstream documentation, resolves newly cited arXiv papers, and retains verified publisher DOIs for architectures such as TinyNeXt. CI builds the catalogue offline and checks that every installed model has a citation.

```sh
uv sync --locked --extra rag --python 3.15.2
uv run --locked --extra rag python tools/refresh_literature.py --catalog-only
```
