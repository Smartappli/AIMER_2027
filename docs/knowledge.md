# Scientific search and the Athena vocabulary

The workshop answers a model-selection question by finding public papers and following their attributed links to installed timm, SMP and Ultralytics models. The knowledge service has its own PostgreSQL 19 database. It holds titles, abstracts, identifiers, upstream attribution, available reuse information, models and citation scopes. Qdrant holds a UUID and a dense vector for each publication. A dedicated Neo4j Community database stores the publication and terminology edges used for local GraphRAG. The institutional databases and medical object store are separate.

## Workspace knowledge bases

Sign in on a hospital or team subdomain and open **Scientific catalogue → Workspace knowledge bases**. Every member can create a **Personal** base. The workspace owner can also create a **Group** base and select readers from active members, or an **Entire workspace** base for all members. A user who belongs to two hospitals has independent bases and rights in each. The workspace owner has no automatic access to another person's personal base. The creator manages a group or personal base, and the current workspace owner manages workspace-wide sources.

1. Name the base and select its visibility. In a group base, use **Knowledge base settings** to grant or revoke readers. Visibility is fixed on creation. Group grants are scoped to that base.
2. Use **Add research source** to enter a title and research text you have permission to share. Each source accepts up to 16,000 characters and 64 passages. Use a non-identifying title. The institutional envelope binds the immutable body to its tenant, knowledge base and document UUID. Moving the ciphertext to another base invalidates verification. PostgreSQL stores the ciphertext alongside source metadata. Provision the same institutional keys used for medical objects before adding sources. [Encryption and signature verification](architecture.md#how-medical-records-are-encrypted-and-signed)
3. Enter a private question in the base or select that base in the scientific catalogue. The portal combines exact word overlap in PostgreSQL with character-trigram similarity in Qdrant using reciprocal rank fusion. Both indexes use a random key specific to the base. This private retriever can match spelling variations. It builds an extractive answer from up to three exact source sentences, with links to numbered passages. The full matching passages remain available for review. Private text is never sent to arXiv, PubMed, Ollama or Langfuse.
4. Open a citation to verify the text. Source and search requests check both current tenant membership and base access. Withdrawal immediately removes a source from readings, citations and word search. An unavailable Qdrant leaves word search available. Pending vector writes and purges can be retried by running `python manage.py sync_workspace_knowledge` in the portal. Use `--rebuild` after restoring the private vector collection. Remove an empty base after its withdrawals have been processed.

The private Qdrant collection contains opaque source and passage IDs, scope filters and keyed sparse vectors. Treat the indexes and their backups as confidential derived data. Protect source titles and membership metadata in PostgreSQL and protect temporary processing memory. When restoring, use coordinated database, key-registry and vector backups. [Scoped retrieval](../website/workspace_search.py) · [Three-hospital isolation and recovery tests](../website/test_workspace_knowledge.py)

## How retrieval works

The [scientific search diagram](architecture.md#scientific-search-and-evidence) shows how the local stores, the two public agents and the optional private generator contribute to an answer.

1. An architecture name resolves directly to the installed model catalogue. For a research topic, PostgreSQL ranks titles and abstracts using full-text search. Qdrant searches the same corpus with cosine similarity. Latent semantic indexing learns a 64-dimensional basis (or fewer dimensions for a small corpus) from those papers. It runs locally and needs no external embedding credentials.
2. With a vocabulary installed, the retriever resolves normalized phrases, synonyms and codes against OMOP. Neo4j executes a parameterized Cypher traversal. A path can follow a direct mention, one immediate SNOMED CT descendant or an active `Maps to` relationship. It then follows the paper’s attributed citation to the model. The response exposes the publication, source and destination codes, relationship and vocabulary release. A mention describes text in a paper. Read its context before interpreting it as evidence.
3. Reciprocal rank fusion combines lexical, vector and graph results. The graph provides a local, inspectable path for entity-centred questions. Global community summaries would address a different question, such as themes across all papers. The current benchmark evaluates retrieval for individual research questions. [Microsoft GraphRAG query modes](https://microsoft.github.io/graphrag/query/overview/) · [Qdrant hybrid search](https://qdrant.tech/documentation/search/hybrid-queries/)
4. The catalogue agent runs alongside separate LangChain retrieval agents for arXiv and PubMed. Each public agent can broaden an empty successful result once, using arXiv abstract syntax or PubMed Title/Abstract syntax. Each has a 16-second total deadline. The evidence agent checks study findings against the versioned source file. If a topical search lacks reviewed findings, the catalogue searches curated studies and prioritizes verified cards. Public discoveries appear under their provider with canonical links.

The evidence agent marks a catalogue citation when the live search returns the same arXiv ID or PMID from its provider. This shows how the publication was found. Validation evidence comes from the population and results documented in the study card. A newly discovered paper requires a curated model link before it can support a recommendation.

## Verify a running search

Sign in on a hospital subdomain and open **Scientific catalogue**. Select **Segmentation** and enter `polyp segmentation` in **Public research keywords**. To inspect the same response, open a Python shell in the running service with `docker compose -p aimer -f compose.knowledge.yaml exec knowledge python` and enter this example.

```python
import httpx

query = {"goal": "segmentation", "format": "2d", "lang": "en", "public_query": "polyp segmentation"}
response = httpx.post("http://127.0.0.1:8010/recommend", json=query, timeout=45)
response.raise_for_status()
answer = response.json()
print({key: answer[key] for key in ("catalog_status", "vector_status", "graph_status", "generation_status")})
print([(source["source"], source["status"], len(source["publications"])) for source in answer["literature"]])
```

| Response field | Interpretation |
| --- | --- |
| `catalog_status` | `ok` means PostgreSQL answered. The result can contain zero matching models. |
| `vector_status` | `ready` means the dense branch completed. `not_requested` is normal for direct model lookups. When Qdrant is unavailable, the service keeps PostgreSQL results and available ontology paths. |
| `graph_status` | `ready` indicates a published ontology traversal. `no_match` means the vocabulary contained no matching active term. `pending`, `no_vocabulary` and `unavailable` identify separate operational conditions. |
| `literature` | Each live provider reports `ok`, `busy`, `unavailable` or `local_only`. An empty list is expected when live search is disabled or no public topic was requested. |
| `generation_status` | `applied` means Ollama returned at least one valid model and citation selection. `disabled`, `no_selection` and `unavailable` retain the catalogue ranking. `not_requested` means there was no supported candidate to rank. |

Blinded comparisons and benchmark runs require the requested retrieval methods. A Qdrant outage during a topical query prevents the service from creating a reduced comparison under the name of the full method. For telemetry, check the trace independently in your configured Langfuse project. [Trace configuration](observabilite.md#langfuse-traces)

## Input and output safeguards

The portal sends a CSRF-protected POST to search. The knowledge service validates field names, types, lengths, normalized text and enumerated choices before calling tools or starting tracing. It rejects duplicate keys, oversized requests and recognizable identifiers such as email addresses. Users should enter research descriptors only. Pattern matching cannot establish that clinical free text has been anonymized.

Only phrases composed entirely of approved scientific terms can reach the public literature services. A phrase containing an unknown term stays in local retrieval. Model names and local `q` values stay local. A recommendation with no public keywords can use a predefined public topic for its task. Set `LITERATURE_LIVE=0` for offline operation. The optional private generator can select only model and paper identifiers from the retrieved evidence. The server supplies the displayed guidance and resolves links. Langfuse records stage timings, counts, source status and public identifiers.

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
## Updating the timm bibliography

When a dependency pull request changes the timm version, run the following in `imaging/`. Commit the refreshed evidence files on the same branch as the pin and lockfile. The refresh reads the tagged upstream documentation, resolves newly cited arXiv papers, and retains verified publisher DOIs for architectures such as TinyNeXt. CI builds the catalogue offline and checks that every installed model has a citation.

```sh
uv sync --locked --extra rag --python 3.15.2
uv run --locked --extra rag python tools/refresh_literature.py --catalog-only
```
