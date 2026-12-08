# Scientific search and the Athena vocabulary

The workshop answers a model-selection question by finding public papers and following their attributed links to installed timm, SMP and Ultralytics models. The knowledge service has its own PostgreSQL 19 database. It holds titles, abstracts, identifiers, upstream attribution, available reuse information, models and citation scopes. Qdrant holds a UUID and a dense vector for each publication. A dedicated Neo4j Community database stores the publication and terminology edges used for local GraphRAG. The institutional databases and medical object store are separate.

## How retrieval works

1. An architecture name resolves directly to the installed model catalogue. For a research topic, PostgreSQL ranks titles and abstracts using full-text search. Qdrant searches the same corpus with cosine similarity. Latent semantic indexing learns a 64-dimensional basis (or fewer dimensions for a small corpus) from those papers. It runs locally and needs no external embedding credentials.
2. With a vocabulary installed, the retriever resolves normalized phrases, synonyms and codes against OMOP. Neo4j executes a parameterized Cypher traversal. A path can follow a direct mention, one immediate SNOMED CT descendant or an active `Maps to` relationship. It then follows the paper’s attributed citation to the model. The response exposes the publication, source and destination codes, relationship and vocabulary release. A mention describes text in a paper. Read its context before interpreting it as evidence.
3. Reciprocal rank fusion combines lexical, vector and graph results. The graph provides a local, inspectable path for entity-centred questions. Global community summaries would address a different question, such as themes across all papers. The current benchmark evaluates retrieval for individual research questions. [Microsoft GraphRAG query modes](https://microsoft.github.io/graphrag/query/overview/) · [Qdrant hybrid search](https://qdrant.tech/documentation/search/hybrid-queries/)
4. LangChain queries arXiv and PubMed concurrently with the local catalogue. The optional **Public research keywords** field explicitly supplies the external query. Without public keywords a recommendation sends a predefined research topic. The architecture field and the local-only `/retrieve?q=…` API stay local. `/retrieve?public_query=…` searches all three sources. Live results appear under the originating provider with canonical links. Each provider has an independent deadline and status. Set `LITERATURE_LIVE=0` for offline operation.

## Import a licensed Athena dump

Use an institutional Athena export that includes SNOMED CT. An administrator with the applicable rights downloads the ZIP to private storage. The import accepts the ZIP as delivered or a directory of extracted TSV files. It streams five OMOP CDM 5.4 vocabulary tables: `VOCABULARY`, `CONCEPT`, `CONCEPT_SYNONYM`, `CONCEPT_RELATIONSHIP` and `CONCEPT_ANCESTOR`. It reads headers, validates the presence of a dated, active SNOMED vocabulary, records its release and SHA-256 fingerprint, and rebuilds the public-paper mentions in one PostgreSQL transaction. An error rolls back the replacement. Additional clinical and vocabulary tables in the export are outside this search schema. Source language identifiers remain in `omop.concept_synonym`. Language coverage depends on the export. [OHDSI CDM 5.4](https://ohdsi.github.io/CommonDataModel/cdm54.html) · [Athena](https://athena.ohdsi.org/) · [SNOMED licensing](https://www.snomed.org/get-snomed)

Supply independent `KNOWLEDGE_DB_PASSWORD`, `QDRANT_API_KEY` and `NEO4J_PASSWORD` values via the deployment environment. The knowledge services can start independently of the portal. Use the same Compose project name when starting the full workshop.

```sh
docker compose -p aimer -f compose.knowledge.yaml up -d --build knowledge-graph-index
```

For a single incoming archive, set `ATHENA_EXPORT_DIR` to an existing directory (for example `D:/OMOP` on Windows). The importer mounts it read-only, waits for one stable ZIP with a readable central directory, validates the input during streaming and exits after importing it. Keep only the intended ZIP in this inbox. Run the same command with `--force-recreate athena-import` for a subsequent release.

```sh
docker compose -p aimer -f compose.knowledge.yaml --profile vocabulary up -d athena-import
docker compose -p aimer -f compose.knowledge.yaml logs -f athena-import
```

To select an explicit file or an extracted directory in the mount, run the importer directly.

```sh
docker compose -p aimer -f compose.knowledge.yaml run --rm athena-import python -m atelier_ml.terminology /athena/vocabulary.zip
docker compose -p aimer -f compose.knowledge.yaml exec knowledge-postgres psql -U aimer_knowledge -c 'SELECT version, imported_at, fingerprint FROM kb.vocabulary_release'
```

Keep the archive and database backups in licensed storage. Size the PostgreSQL data volume for the uncompressed tables, indexes, WAL and temporary space. Container ports are internal. Use a protected network and encrypted connections for cross-host deployment. For a catalogue rebuild, run `python -m atelier_ml.catalog` in the knowledge container. Publication switches to the new Qdrant collection after vector upload and metadata validation. The previous collection stays readable by requests already in progress. Back up PostgreSQL and Qdrant together. Operators can remove superseded or interrupted `aimer_papers_*` collections after confirming the active name in `kb.catalog`, draining readers and verifying a backup.

## Neo4j projection and recovery

The `knowledge-graph-index` service reconciles the catalogue and vocabulary fingerprints once a minute. It publishes only the graph needed by the article corpus. Model, paper and concept nodes have edition-scoped identifiers. `CITES` and `MENTIONS` connect the evidence, and `HAS_CHILD` and `MAPS_TO` support one-hop expansion. Mapping validity dates and active concept checks apply at query time. PostgreSQL supplies names, citation scopes and release information.

```mermaid
flowchart LR
    Model -->|CITES| Paper
    Paper -->|MENTIONS| Concept
    Parent -->|HAS_CHILD| Concept
    Source -->|MAPS_TO| Concept
```

The service writes a new Neo4j edition, verifies each batch, and then publishes its ID in `kb.graph_release`. An interrupted build leaves the last published edition intact. The retriever uses an edition only when both fingerprints match. If it is pending or unavailable, the API reports `graph_status` and continues with PostgreSQL and Qdrant. Direct model lookups do not need the graph. Use `docker compose exec knowledge python -m atelier_ml.graph` to reconcile immediately. Keep Neo4j’s data volume private. A missing Neo4j volume can be regenerated from a restored PostgreSQL catalogue and vocabulary. Old editions can be retired after draining readers and checking `kb.graph_release`. [Neo4j Query API](https://neo4j.com/docs/query-api/current/query/)

## Compare retrieval over time

The imaging CI publishes `benchmark-recherche/run.json` per commit. It contains Recall@5, reciprocal rank, per-query IDs and latency, the corpus fingerprint and the vocabulary release. The integration suite uses five public bibliographic judgments and three fabricated terminology cases for synonym, hierarchy and mapping traversal. Use approved, independent judgments from each institution to assess clinical research use. For an installed catalogue, run a benchmark with your own JSON cases from the imaging directory.

```sh
uv run --locked --extra rag python -m benchmarks.retrieval --cases benchmarks/retrieval_reference.json
```
