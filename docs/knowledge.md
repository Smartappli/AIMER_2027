# Scientific search and the Athena vocabulary

**English** · [Français](fr/knowledge.md) · [Nederlands](nl/knowledge.md) · [Deutsch](de/knowledge.md)

The workshop answers a model-selection question by finding public papers and following their attributed links to installed timm, SMP and Ultralytics models. The knowledge service has its own PostgreSQL 19 database. It holds titles, abstracts, identifiers, upstream attribution, available reuse information, models and citation scopes. Qdrant holds a UUID and a dense vector for each publication. A dedicated Neo4j Community database stores the publication and terminology edges used for local GraphRAG. The institutional databases and medical object store are separate.

## Choosing models for a study

Open **Scientific catalogue** and describe what you want to measure. Select the task, image format and available annotations. For example, enter *Which models could segment colorectal polyps on colonoscopy images?*, select segmentation, 2D and pixel masks, and optionally approve `polyp segmentation colonoscopy` for public literature discovery. A model identifier is optional.

**Models to compare** shows up to three candidates with a reviewed study for the exact catalogue model. For the example above, both U-Net and U-Net++ have a published CVC-ColonDB evaluation. Its 380 images came from 15 sequences. The source documents a held-out dataset. Establishing independence between hospitals requires further evidence. Open the linked passage to check the population and each model's own metrics. [Reviewed study, PDF](https://arxiv.org/pdf/2006.11392v4#page=7)

The reading perspective changes the follow-up question and highlights one field from the same study. Physicians see the population, researchers see the external validation, and data analysts see the reported metrics. The study-team view highlights annotations. The complete evidence card remains available in each view. Classification studies on ImageNet and detection studies on PASCAL VOC carry their original population labels.

| Stage | What the workshop supplies |
| --- | --- |
| Clarify the task | Questions in English, French, Dutch or German check whether pixel masks, image labels or per-instance boxes or polygons are available. An unknown annotation type yields a provisional shortlist. An incompatible type yields a clarification. |
| Retrieve studies | Local search accepts the full research question. PubMed searches approved terms in titles and abstracts. arXiv searches them in abstracts. Each agent can broaden an empty result once. Privately scoped sources use their own access-controlled passage search. |
| Compare candidates | The optional local generator uses a task-specific comparison prompt with supplied public records. The server verifies cited identifiers. A shortlist entry requires a model-bound, reviewed study. Recognised subject terms are matched to the reviewed population and annotations. Unrecognised topics and unmatched populations can still return bibliography for investigation. |

The presentations share one evidence policy. A paper found in live discovery enters the reading list. A reviewed model–study link is required before its findings can support a candidate. Seven reviewed model–study pairs currently cover four models. The shortlist expresses suitability for a research comparison. Its order does not establish superiority on a new cohort.

### Profile the input data on site

Prepare a local manifest with a `cases` list. Each case has a relative `image` path and optionally a `mask`, an image-level `label`, or a `planes` list of reference boxes in the [counting benchmark format](benchmark.md#evaluate-a-private-dataset). Run this command in the imaging environment and attach the resulting JSON to the scientific catalogue form.

```sh
uv run --locked python -m workshop_ml.input_profile /site/study/manifest.json > input-profile.json
```

The site profiler measures image counts, format, ranges of width, height and slice count, annotation coverage and image–mask grid alignment. It uses the same image readers and alignment check as segmentation training. The uploaded summary accepts only the versioned schema and numeric aggregates. The portal sends the derived image format, annotation category and review status to the catalogue. A mixed format, incomplete reference labels or misaligned masks prompts a data review before suggesting training candidates. Class names, paths, pixels and DICOM identifiers stay on site. Label correctness and cohort independence require separate assessment.

## Watch, retrieve and index research PDFs

PDFium indexes native text first. Docling handles suspected scans and the tables cited by study evidence cards. [PDF extraction evaluation](pdf-extraction.md)

The optional `literature-watch` service maintains a shared library of reusable scientific PDFs. It runs once at startup and then daily by default. Configure `LITERATURE_OBJECT_ACCESS_KEY` and `LITERATURE_OBJECT_SECRET_KEY` for the dedicated RustFS service. Set `UNPAYWALL_EMAIL` to an institutional contact to enable DOI fallback. The portal uses its own membership check to serve archived PDFs.

```sh
docker compose --profile literature-watch up -d --build knowledge knowledge-rustfs literature-watch document-indexer
docker compose logs literature-watch document-indexer
```

| Agent | Input and handoff |
| --- | --- |
| Literature watch | Searches recent arXiv and PubMed results for the configured public topics. Up to four results per provider and topic enter a PostgreSQL queue keyed by publication ID. The default topics cover segmentation, classification and counting. |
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

The automatic shared-library policy accepts CC0, CC BY and CC BY-SA copies. The resolver validates HTTPS destinations and redirects against configured scholarly hosts. Add an institutional repository host through `LITERATURE_PDF_HOSTS` when needed. A publisher login page or an unresolved DOI leaves the article awaiting access. The service retries missing copies after seven days and transient failures after one hour when the next cycle runs. Each worker locks one queue row at a time. The queue retains its handoff between restarts. [arXiv licensing](https://info.arxiv.org/help/license/index.html) · [PMC distribution and licenses](https://pmc.ncbi.nlm.nih.gov/tools/pmcaws/) · [Unpaywall DOI service](https://unpaywall.org/products/api)

In the catalogue, search for a subject and open **Passages from the research PDF library**. Each excerpt shows its source page and a link to the archived PDF. Verify the study design before curating a model–study card. PDF keywords alone never establish an annotation method, a performance metric or external validation for a model. A PDF with no extractable text is marked `no_text`. Back up the RustFS bucket, PostgreSQL and Qdrant together. Operators can inspect progress in PostgreSQL.

```sql
SELECT status, count(*) FROM kb.literature_watch GROUP BY status ORDER BY status;
SELECT pid, doi, license, sha256, indexed_at, last_error FROM kb.literature_watch ORDER BY seen_at DESC LIMIT 20;
```

## Workspace knowledge bases

Sign in on a hospital or team subdomain and open **Scientific catalogue → Workspace knowledge bases**. Every member can create a **Personal** or **Group** base. Only its creator can access a personal base. For a group base, the creator chooses readers from the workspace’s active members. Only the current workspace owner can create and manage an **Entire workspace** base, which all members can read. A user who belongs to two hospitals has independent bases and rights in each.

1. Name the base and choose its visibility at creation. In a group base, the creator can add or remove readers at any time under **Knowledge base settings → Group readers**. Once saved, the change applies to the next request to open the base, read a source or run a search.
2. Use **Add research source** to enter a title and research text you have permission to share. Each source accepts up to 16,000 characters and 64 passages. Use a non-identifying title. The institutional envelope binds the immutable body to its tenant, knowledge base and document UUID. Moving the ciphertext to another base invalidates verification. PostgreSQL stores the ciphertext alongside source metadata. Provision the same institutional keys used for medical objects before adding sources. [Encryption and signature verification](architecture.md#how-medical-records-are-encrypted-and-signed)
3. Ask a private question in the base or select that base in the scientific catalogue. The portal combines word matches, character trigrams and, when enabled, BGE-M3 semantic matches using reciprocal rank fusion. The local embedding server receives the question or the source title and passage. Qdrant stores 1,024-dimensional vectors with coordinates transformed using the base’s key. The answer quotes up to three sentences from sources the reader can open.
4. Open a citation to verify the text. Source and search requests check both current tenant membership and base access. Withdrawal immediately removes a source from readings, citations and word search. An unavailable Qdrant leaves word search available. Pending vector writes and purges can be retried by running `python manage.py sync_workspace_knowledge` in the portal. Use `--rebuild` after restoring the private vector collection. Remove an empty base after its withdrawals have been processed.

Group readers can search and open cited sources. The creator manages the reader list, adds and withdraws sources, and can revoke access while a reader is signed in. Subsequent requests, including a direct citation URL, check the saved permissions. Select the hospital or team subdomain that owns the base before editing its readers.

Enable private semantic search independently by setting `WORKSPACE_EMBEDDING_URL` on the portal. Use the internal URL of the institution’s Ollama server with `bge-m3:567m` installed. Apply migrations and run `python manage.py sync_workspace_knowledge` in the portal to index existing sources and retry pending work. An empty setting keeps PostgreSQL word search and Qdrant trigram search active. If Qdrant is offline, PostgreSQL can still return word matches.

Qdrant stores opaque source and passage IDs, access scopes, keyed sparse trigrams and, when enabled, dense BGE-M3 vectors with coordinates transformed per base. Protect the indexes as confidential derived data. A restore requires the matching database, key registry and vector backups. [Scoped retrieval](../website/workspace_search.py) · [Three-hospital isolation and recovery tests](../website/test_workspace_knowledge.py)

## How retrieval works

The [scientific search diagram](architecture.md#scientific-search-and-evidence) shows how the local stores, the two public agents and the optional private generator contribute to an answer.

1. An architecture name resolves directly to the installed model catalogue. For a research topic, PostgreSQL ranks titles and abstracts using full-text search. Qdrant searches the same corpus with cosine similarity. Latent semantic indexing learns a 64-dimensional basis (or fewer dimensions for a small corpus) from those papers. It runs locally and needs no external embedding credentials.
2. With a vocabulary installed, the retriever resolves normalized phrases, synonyms and codes against OMOP. Neo4j executes a parameterized Cypher traversal. A path can follow a direct mention, one immediate SNOMED CT descendant or an active `Maps to` relationship. It then follows the paper’s attributed citation to the model. The response exposes the publication, source and destination codes, relationship and vocabulary release. A mention describes text in a paper. Read its context before interpreting it as evidence.
3. Reciprocal rank fusion combines lexical, vector and graph results. The graph provides a local, inspectable path for entity-centred questions. Global community summaries would address a different question, such as themes across all papers. The current benchmark evaluates retrieval for individual research questions. [Microsoft GraphRAG query modes](https://microsoft.github.io/graphrag/query/overview/) · [Qdrant hybrid search](https://qdrant.tech/documentation/search/hybrid-queries/)
4. The catalogue agent runs alongside separate LangChain retrieval agents for arXiv and PubMed. Each public agent can broaden an empty successful result once, using arXiv abstract syntax or PubMed Title/Abstract syntax. Each has a 16-second total deadline. The evidence agent checks study findings against the versioned source file. If a topical search lacks reviewed findings, the catalogue searches curated studies and prioritizes verified cards. Public discoveries appear under their provider with canonical links.

The evidence agent marks a catalogue citation when the live search returns the same arXiv ID or PMID from its provider. This shows how the publication was found. Validation evidence comes from the population and results documented in the study card. A newly discovered paper requires a curated model link before it can support a recommendation.

### Automatic routing for recommendations

`/recommend` uses RAG by default and reports the selected agent in `route`. A question such as *Which models for polyps with external validation and Dice?* invokes KAG. It looks up the subject in the catalogue and ontology, then checks every requested finding against the same reviewed model–study card. Named metrics require a cited table cell. The response retains the study's wording about validation and the bibliography when evidence is insufficient.

When `OLLAMA_URL` is set, both RAG synthesis and CAG use the local MedGemma 2 26B model by default. Knowledge loads the 26B model in the background at startup and keeps it in memory between requests. Set `OLLAMA_PRELOAD=0` for on-demand loading. Install it on the Ollama server with `docker compose exec ollama ollama pull medgemma2:26b`. Set `OLLAMA_MODEL` to select another installed model. A methods question such as *Compare Dice and IoU* can use CAG. The public guide covers Dice, IoU, precision and recall in all four portal languages. Ollama receives the versioned guide as a reusable prefix and canonical metric names. The portal displays only cited guide passages. `guide.cached_tokens` gives the number of prompt tokens Ollama reports reusing, or `null` if unreported. A missing generator, failed request or unsupported selection returns to RAG with `cag_status`. Retrieval-only searches, blinded comparisons and private workspace sources use their existing paths. [Guide passages](../imaging/evidence/method-guide.json) · [Ollama generation API](https://docs.ollama.com/api/generate)

On memory-constrained CPU hosts, `OLLAMA_CPU_REPACK=0` can reduce startup overhead. The 26B ranker memory-maps its weights and performs a one-token readiness check. The portal sends `Prefer: respond-async`. With preloading enabled it waits up to one second for a ranking on each request. While it is pending, the bibliography stays visible and later polls reuse the same public-evidence job. The background inference has a 90-second limit. Synchronous API callers retain the 40-second ranking budget. If Ollama restarts during this check, polling continues through two failed attempts, with a three-second pause before each retry. A third consecutive failure reports `unavailable`.

A general research question such as *ulcers on colonoscopy* follows RAG. When the target cannot be matched to a reviewed population, the ranker receives a compact list of public study populations or paper titles. The catalogue still shows the full references. `no_selection` means the model returned no supported choice. `advice.status=insufficient_evidence` means the study cards do not establish suitability for the requested target.

The cold-start budget is per catalogue request. `warming` returns the available bibliography immediately. The signed, user- and tenant-bound continuation at `/modeles/synthese/` checks readiness and refreshes the public answer while the page stays open. It preserves any private KB results. The total time from clicking to synthesis includes model loading. Polling stops when the signed ticket expires after 300 seconds. Repeat the search to obtain a new ticket if the model is still loading. For installation, diagnostics and a repeatable cold test, see the [hospital operations instructions](hospital-installation.md#local-inference).

## Verify a running search

Sign in on a hospital subdomain and open **Scientific catalogue**. Select **Segmentation** and enter `polyp segmentation` in **Public research keywords**. To inspect the same response, open a Python shell in the running service with `docker compose -p aimer -f compose.knowledge.yaml exec knowledge python` and enter this example.

```python
import httpx

query = {
    "q": "Which models could segment colorectal polyps on colonoscopy images?",
    "goal": "segmentation", "format": "2d", "annotations": "masks", "audience": "researcher",
    "lang": "en", "public_query": "polyp segmentation colonoscopy",
}
response = httpx.post("http://127.0.0.1:8010/recommend", json=query, timeout=45)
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
| `literature` | Each live provider reports `ok`, `busy`, `unavailable` or `local_only`. An empty list is expected when live search is disabled or no public topic was requested. |
| `generation_status` | `warming` means the model is starting or a background ranking is pending. `applied` means the server validated the selection. `no_selection` retains the bibliography after an empty selection. `disabled` means generation is off and `unavailable` means the attempt failed. `not_requested` applies to KAG and requests without rankable candidates. |

Blinded comparisons and benchmark runs require the requested retrieval methods. A Qdrant outage during a topical query prevents the service from creating a reduced comparison under the name of the full method. For telemetry, check the trace independently in your configured Langfuse project. [Trace configuration](observabilite.md#langfuse-traces)

## Input and output safeguards

The portal sends a CSRF-protected POST to search. The knowledge service validates field names, types, lengths, normalized text and enumerated choices before calling tools or starting tracing. It rejects duplicate keys, oversized requests and recognizable identifiers such as email addresses. Users should enter research descriptors only. Pattern matching cannot establish that clinical free text has been anonymized.

Only phrases composed entirely of approved scientific terms can reach the public literature services. A phrase containing an unknown term stays in local retrieval. Model names and local `q` values stay local. A recommendation with no public keywords can use a predefined public topic for its task. Set `LITERATURE_LIVE=0` for offline operation. For RAG the optional generator selects model and paper identifiers from the retrieved evidence. For CAG it selects passage identifiers from the public guide. The server supplies the displayed guidance and resolves links. Langfuse records stage timings, counts, source status and public identifiers.

## Study evidence

Expand **Study evidence** below a publication to see annotations, population, reported metrics and external validation for that exact model and study. Each reported finding links to a short source passage, publication version and PDF page. The first release contains seven reviewed model–study pairs from five papers. It includes separate datasets in the same paper and separate model results on the same dataset. An unreviewed relationship or an undocumented field is marked explicitly. A benchmark on an unseen dataset establishes only the scope described in its source.

To curate another study, add its publication version, page locators, short excerpts, exact catalogue model, study identifier and four fields to `imaging/evidence/study-cards.json`. Use `null` for a field missing from the reviewed passages. Rebuild the catalogue with `python -m workshop_ml.catalog` in the knowledge environment. PostgreSQL binds each card to its model and publication and includes it in the catalogue fingerprint. For example, the CVC-ColonDB cards identify the separate U-Net and U-Net++ baseline rows. [PraNet, Table 2](https://arxiv.org/pdf/2006.11392v4#page=7)

## Three-hospital blinded evaluation

In the central Django administration open **Blinded recommendation evaluations**, choose **Add**, enter research keywords and a task, and select three distinct hospitals. A panel freezes up to three candidates per method in one PostgreSQL snapshot. The comparison uses local lexical and vector retrieval for one list, and graph-assisted retrieval with study evidence review for the other. The panel stores the source edition and both candidate lists. Live discoveries and optional generated rankings are excluded from this comparison.

Hospital members open **Scientific catalogue → Blinded recommendation evaluations** on their own subdomain. Each hospital sees A and B in a stable, randomized order. The three assignments include both possible orders. Reviewers see model names, studies and passages. They score relevance and evidence support from 1 to 5. Each hospital and each reviewer can submit once per panel. After the third submission, each participating hospital sees the methods and their mean scores. These scores measure the reviewers’ assessment of the recommendations.

## Import a licensed Athena dump

Use an institutional Athena export that includes SNOMED CT. An administrator with the applicable rights downloads the ZIP to private storage. The import accepts the ZIP as delivered or a directory of extracted TSV files. It streams five OMOP CDM 5.4 vocabulary tables: `VOCABULARY`, `CONCEPT`, `CONCEPT_SYNONYM`, `CONCEPT_RELATIONSHIP` and `CONCEPT_ANCESTOR`. It reads headers, validates the presence of a dated, active SNOMED vocabulary, records its release and SHA-256 fingerprint, and rebuilds the public-paper mentions in one PostgreSQL transaction. An error rolls back the replacement. Additional clinical and vocabulary tables in the export are outside this search schema. Source language identifiers remain in `omop.concept_synonym`. Language coverage depends on the export. [OHDSI CDM 5.4](https://ohdsi.github.io/CommonDataModel/cdm54.html) · [Athena](https://athena.ohdsi.org/) · [SNOMED licensing](https://www.snomed.org/get-snomed)

Supply independent `KNOWLEDGE_DB_PASSWORD`, `QDRANT_API_KEY` and `NEO4J_PASSWORD` values via the deployment environment. The knowledge services can start independently of the portal. Use the same Compose project name when starting the full workshop.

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
