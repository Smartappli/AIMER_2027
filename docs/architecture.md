# Workshop architecture

**English** · [Français](fr/architecture.md) · [Nederlands](nl/architecture.md) · [Deutsch](de/architecture.md)

Where the data goes depends on what you do. Upload an image for a job and the portal puts it in encrypted object storage. Run federated training or read an Orthanc slice and the worker reads the image at the hospital. Ask for a model recommendation and the portal searches the scientific catalogue. With live literature search enabled, public searches use terms from a fixed scientific vocabulary. An empty public-keyword field uses the predefined topic for the selected task without a separate approval step. The private question stays in the workspace. [Workshop guide](workshop.md)

## Service map

An operator can deploy this stack for one institution, or install only the imaging worker on a machine that joins an existing hospital over HTTPS. The scientific catalogue renders its optional 3D presenter in the user's browser. Voice playback uses a local speech engine and does not add a service to the retrieval pipeline. [Hospital installation](hospital-installation.md) · [Scientific presenters](scientific-avatars.md)

Read each arrow from the component that starts the request. Alpha, Beta and Gamma each have their own copy of the hospital group. Dotted lines follow the optional native Flower deployment. Compose runs the roles together for development. An institutional deployment supplies its own site mounts, credentials, network boundaries and TLS. [Deployment configuration](../compose.yaml) · [Installation and operations](exploitation.md)

```mermaid
flowchart LR
    accTitle: Workshop services and institutional data paths
    accDescr: Owners and site workers use the portal. Workers exchange objects through the gateway. Independent hospital evaluators review frozen models. The portal sends research descriptors to the knowledge service.
    users["Researchers and workspace owners"]
    subgraph shared["Shared workshop"]
        portal["Django portal on Granian ASGI"]
        pg[("PostgreSQL 19<br/>identities, jobs and studies")]
        records["Medical storage adapter<br/>and object gateway"]
        rust[("RustFS<br/>encrypted objects")]
        release["Model release service"]
        search["Scientific knowledge service"]
    end
    subgraph site["Each participating hospital"]
        worker["Imaging worker"]
        data["Local datasets or Orthanc PACS"]
        review["Independent evaluator<br/>and private holdout"]
    end
    kms["Institutional KMS"]
    flower["Flower gRPC coordinator"]
    users --> portal
    worker -->|jobs and progress| portal
    worker -->|read| data
    worker -->|signed transfers| records
    portal --> pg
    portal -->|uploads and results| records
    records --> rust
    records --> kms
    release -->|decisions| portal
    release -->|checkpoint| records
    release -->|evaluate| review
    worker -.->|signed training commitments| flower
    review -.->|ciphertexts and approved aggregate| flower
    portal -->|research query| search
```

The storage box represents two entry points to the same encryption code. The portal handles browser uploads and downloads in process. Workers and the release service use the separately served `object-gateway` with a signed, expiring grant for one object and HTTP method. The portal and gateway log object-access outcomes in PostgreSQL when they have an identifiable object and actor. A signed grant used with the wrong HTTP method creates a denied `RecordAccess` entry. A missing or invalid grant returns HTTP 403 before an audit row is created. [Storage adapter and gateway](../website/medical_storage.py) · [Key custody and recovery](medical-records.md)

## How medical records are encrypted and signed

The portal and object gateway seal each uploaded image, mask, counting report and model checkpoint before it enters RustFS. The local dataset archive command uses the same format for site exports. Version 1 stores a readable header with the key version and wrapped document key, followed by the encrypted payload, its authentication tag and an institutional signature. Object identifiers belong in the header, so they must exclude patient names and other identifying details. [Envelope implementation](../website/envelope.py) · [Storage adapter](../website/medical_storage.py)

| Mechanism | What it protects in this implementation |
| --- | --- |
| AES-256-GCM | A fresh random 32-byte document key and 12-byte nonce encrypt each payload. The complete header prefix is authenticated as additional data. The 16-byte tag detects changes to the ciphertext or bound header. [NIST SP 800-38D](https://csrc.nist.gov/pubs/sp/800/38/d/final) |
| ML-KEM-768 | The writer encapsulates a fresh shared secret to the institution’s enrolled public key. The envelope stores the encapsulation ciphertext. On read, the institutional KMS uses its private key to recover the shared secret. [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) |
| HKDF-SHA-384 and AES-GCM key wrapping | HKDF derives a 32-byte wrapping key from the shared secret, a fresh 48-byte salt, a format-specific label and the canonical object attributes. A second AES-GCM operation wraps the document key with its own 12-byte nonce and authenticates those attributes. [RFC 5869](https://www.rfc-editor.org/rfc/rfc5869.html) |
| ML-DSA-65 | A separate KMS signing key signs a format-specific label followed by the SHA-384 digest of the header prefix, ciphertext and GCM tag. The 3,309-byte signature authenticates the institutional sealing service. Clinical approval is recorded separately. [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) |
| Argon2id | Django stores a salted, memory-hard hash for each new password. On sign-in it recomputes the hash to verify the password, and can upgrade a supported older hash after successful authentication. Medical document keys are generated independently of passwords. [Authentication configuration](../AIMER2027/settings.py) |

### Follow one image through the envelope

1. **Select the hospital’s keys.** The writer reads the active key version for the tenant. It obtains the public keys from AWS KMS and checks each key’s immutable ARN, algorithm and SHA-256 fingerprint against the separately enrolled registry. This binds the recipient and signer to keys the hospital has approved. [Key enrollment and public operations](../website/record_keys.py)
2. **Protect the document key.** The writer generates a random 256-bit document key. ML-KEM encapsulation supplies a shared secret and a 1,088-byte encapsulation ciphertext. HKDF derives the wrapping key from the secret, salt and object context. The writer wraps the document key with AES-GCM. The header stores the encapsulation, salt, nonces and wrapped key. The KMS private keys stay in KMS. [Sealing and key derivation](../website/envelope.py)
3. **Encrypt and sign.** AES-GCM encrypts the image in chunks. Its additional authenticated data includes the format marker, header length and complete header. The scope binds the tenant ID, job ID, input/output role and object identifier. The writer hashes the header prefix, encrypted image and tag with SHA-384, then has the hospital’s signing key sign the domain label and digest. RustFS receives the sealed envelope only after signing succeeds. [Envelope writer](../website/envelope.py) · [Storage adapter](../website/medical_storage.py)
4. **Verify before releasing the image.** A reader supplies the expected object identity. The service validates the header and key version, asks KMS to decapsulate, reproduces the wrapping key and authenticates the wrapped document key. It decrypts into a private temporary file, verifies the GCM tag, then verifies the institutional signature with the enrolled public signing key. Only then can the caller read the file. A changed image, a different tenant scope or a substituted public key fails verification. The storage adapter records the outcome. [Reader and access journal](../website/medical_storage.py) · [Tamper and cross-tenant tests](../website/test_medical_storage.py)

The gateway also checks an expiring grant scoped to the caller’s object and HTTP method. This access check is separate from verifying the stored envelope. The service temporarily holds plaintext and working keys during processing. Production deployments therefore need protected upload spools, temporary volumes and transport. [Gateway configuration and deployment](medical-records.md#trust-and-access)

**Rotation and recovery.** New writes use the active key version. A retired version can open existing records while they are resealed under the new version. A revoked version is refused, including for old backups. The AWS KMS adapter performs private decapsulation and signing. The portal uses the public key objects in `cryptography` for ML-KEM encapsulation and ML-DSA verification. The institution controls KMS permissions, backup custody and retention. Restoring ciphertext requires the matching registry and access to the required private key version. PostgreSQL metadata, transport, backups and processing volumes have their own protection requirements. Integration tests exercise round trips, tampering, tenant substitution, rotation, revocation and restoration with a test KMS. [Recovery runbook](medical-records.md) · [Integration tests](../website/test_medical_storage.py)

## Tenants and authority

The public domain serves central administration. A hospital, research center or university has its own subdomain and PostgreSQL schema. A department, laboratory or faculty can have a child workspace with its own owner and members. For example, `radiology.alpha.localhost` and `alpha.localhost` can give the same person different permissions. `django-tenants` selects the schema from the host. `django-tenant-users` shares the account identity and resolves permissions in the selected workspace. Sessions are tenant-specific. [Django configuration](../AIMER2027/settings.py) · [Institutions, departments and teams](workshop.md#institutions-departments-and-teams)

The shared portal tables hold the tenant registry, imaging jobs, cross-institution studies and blinded ballots. Jobs carry their owning tenant. Study membership and ballot assignments govern access across sites. A member can search the catalogue. The workspace owner submits jobs, sees progress and downloads authorized results. The imaging queue lives in PostgreSQL. The tenant-aware Celery application is available for separately configured tasks. [Portal models](../website/models.py) · [Job leases and worker scope](../website/jobs.py)

## From an image to a result

1. **Submit.** For an upload, the portal seals the image and any mask before writing to RustFS. Each object gets an AES-256-GCM key. Institutional ML-KEM-768 keys and HKDF-SHA-384 protect the document key, and ML-DSA-65 signs the envelope. For a mounted study, the owner selects a site dataset. For Orthanc counting, the portal seals a retrieval descriptor and the authorized worker fetches the DICOM instances at its site. [Encrypted records](medical-records.md) · [Orthanc connector](orthanc.md)
2. **Claim.** A worker authenticates on its tenant host and reports its node and visible hardware. PostgreSQL locks the node and an eligible job, then assigns one device and a five-minute lease. Other workers can claim independent devices concurrently. The worker renews its lease every 30 seconds. The owner sees progress, hardware availability and the queue in the workshop. An expired lease allows a fresh attempt with its own output key. A parent worker can process eligible team uploads. A mounted team dataset requires the team’s own worker. [Device scheduling](federation.md#reserve-a-training-device) · [HTTP contracts](exploitation.md#http-contracts)
3. **Compute.** For binary segmentation, Albumentations transforms each image and mask together and PyTorch trains an SMP decoder with a timm encoder. For counting, Ultralytics processes image tiles and the worker merges overlapping detections into source-plane coordinates. Case-level segmentation explanations can be generated locally from a reviewed checkpoint and aligned image/mask pair. [Imaging workflows](workshop.md) · [Local explanations](model-validation.md#explain-a-case-locally)
4. **Return.** A completed counting job exposes its verified JSON report to the owner. A training job freezes the candidate checkpoint for independent review. A research user can follow the decision and the model’s validation history from the same workspace. [Model validation](model-validation.md)

During each attempt, the worker measures process CPU, resident memory, scratch filesystem capacity and available process I/O counters. It also counts the HTTP body bytes it receives for that job from the object gateway and Orthanc, and the result bytes it submits to the gateway. The owner sees the latest accepted sample alongside the progress bar. Each new lease starts fresh counters. [Resource measurements and their scope](observabilite.md#worker-resources-and-network-traffic)

The owner can open **Workspace activity** on the tenant dashboard. Each entry identifies a user and a named portal action, its HTTP status and response time. The medical-object access journal separately records verification and storage outcomes. [Workspace guide](workshop.md#follow-a-job)

## Cross-institution training and release

| Study mode | Where the next model comes from |
| --- | --- |
| Individual adaptations | Each invited site trains its own version from the same approved seed. |
| Successive training | The next site receives the previous site’s released checkpoint. |
| Portal-managed FedAvg | Sites train from the same round seed. The organizer’s worker aggregates the approved updates, and the portal schedules the next round. |
| Native Flower gRPC | In the encrypted study, the coordinator receives ciphertexts, public counts and the approved aggregate. Three authorized hospital reviewers verify and co-sign the release. The explicit local demo exchanges clear updates. |

Training images and annotations remain on their site mounts for these studies. Each of the three evaluators uses a separately enrolled holdout. The release controls check training provenance, update integrity and influence, independent performance, and aggregate reconstruction where applicable. A pending review prevents distribution. Quarantine blocks download and onward training. The service journals the alert on the `quality-audit` volume for delivery to MLflow when tracking is available. [Study setup and transports](federation.md) · [Four release controls](model-validation.md#four-release-controls)

## Scientific search and evidence

The portal offers three additional knowledge-base scopes within each tenant. A private question is answered from passages the caller may read in the selected personal, group or workspace base. PostgreSQL holds its access rules, source titles, encrypted text and keyed word index. Separate Qdrant collections hold keyed character trigrams and, when enabled, BGE-M3 passage embeddings in base-specific coordinates. Both use opaque identifiers and tenant and base filters. The portal combines these rankings, rechecks access and verifies the source envelope before quoting a sentence. For a combined search, the portal sends the selected task, image format, annotation type, reading perspective and language to the scientific catalogue. An attached site profile replaces the selected annotation category with the type expected for the task if that type is present, or `none` otherwise. If the profile contains exactly one image format, that format also replaces the user’s selection. The catalogue receives the resulting fields and `data_status`, which can report missing annotations, mixed formats or misaligned masks. Private text and questions stay outside the publication graph, external agents, generators, tracing and blinded review packets. [Workspace knowledge bases](knowledge.md#workspace-knowledge-bases)

### Request routing

The recommendation endpoint chooses a route from the task descriptors. KAG checks linked findings against one reviewed model–study card. CAG selects cited passages in the versioned public methods guide. Other questions use RAG, which retrieves the catalogue before optional generation. The portal can display the bibliography while MedGemma loads. Private KB retrieval applies the current tenant and reader permissions independently. [Routing examples and response fields](knowledge.md)

```mermaid
flowchart TD
    Q{"Research question"} -->|Linked study findings| KAG[KAG]
    Q -->|Public methods question| CAG[CAG]
    Q -->|Other questions| RAG[RAG]
    RAG --> B["Public catalogue and bibliography"]
    CAG -->|Selection unavailable| RAG
    KAG --> B
    B --> A["Cited answer"]
    CAG --> A
```

The knowledge service runs on Granian and uses a separate PostgreSQL database. The arrows below follow the evidence from its source to the response. Dotted paths require a configured external or private service. [Knowledge deployment](../compose.knowledge.yaml)

```mermaid
flowchart TB
    accTitle: Sources of a model recommendation
    accDescr: Local publication metadata, article vectors and ontology paths feed the catalogue. Two separate live agents find public papers. The evidence agent checks study cards and citations before returning candidates.
    pg[("PostgreSQL<br/>papers, models, study cards and OMOP")]
    qd[("Qdrant<br/>paper vectors")]
    neo[("Neo4j<br/>publication and terminology graph")]
    cat["Local catalogue agent"]
    words["Approved public terms"]
    ax["arXiv agent"]
    pm["PubMed agent"]
    ev["Evidence agent"]
    gen["Private Ollama ranker"]
    profile["Site input profiler"]
    watch["Literature watch"]
    fetch["PDF retrieval by publication ID or DOI"]
    archive[("RustFS · research PDFs")]
    index["PDFium native passage indexer"]
    docling["Docling page worker · OCR and evidence tables"]
    answer["Candidates, citations and source status"]
    pg --> cat
    qd --> cat
    neo --> cat
    profile -->|format and annotation coverage status| cat
    words --> watch --> fetch --> archive --> index
    index --> pg
    index --> qd
    index -->|selected pages in PostgreSQL| docling
    archive -->|original PDF checked by digest| docling
    docling -->|page, table, row, column and check result| pg
    docling -->|OCR passage vectors| qd
    cat --> ev
    words -.-> ax
    words -.-> pm
    ax -.-> ev
    pm -.-> ev
    ev --> answer
    ev -.-> gen
    gen -.->|validated candidate and citation IDs| answer
```

The catalogue builds publication metadata in PostgreSQL and publishes dense article vectors to Qdrant. The on-demand Athena importer loads a licensed OMOP vocabulary, including SNOMED CT, into PostgreSQL. The graph indexer projects an edition into Neo4j and publishes it only after validation. The catalogue agent fuses lexical, dense and graph rankings. The LangChain arXiv and PubMed agents search concurrently using approved public terms. Private queries stay local. The evidence agent checks study claims against versioned passages, and a live paper can be matched to a citation by its canonical identifier. [Retrieval, Athena and graph recovery](knowledge.md)

An ordinary search can retain lexical and available graph results during a vector outage. A blinded panel requires the requested retrieval methods and freezes two rankings from one snapshot. Three hospitals score masked lists before the portal reveals the methods. Optional Langfuse traces capture timings, source status, counts and public identifiers. [Blinded evaluations](knowledge.md#three-hospital-blinded-evaluation) · [Research telemetry](observabilite.md)

The background watch hands publication IDs to the PDF retrieval worker through PostgreSQL. The indexer consumes archived PDFs, writes page passages and publishes their vectors. The catalogue displays this reading list separately from reviewed model evidence. The site input profiler reads local images and annotations and supplies only structured study descriptors during a user search. [PDF acquisition and indexing](knowledge.md#watch-retrieve-and-index-research-pdfs) · [Input profiling](knowledge.md#profile-the-input-data-on-site)

## Operations and verification

In the central Compose deployment, schema migration waits for the database roles. The portal also waits for the PDF parser and private vector index to pass their health checks. The object gateway can start once migration completes. [Compose service dependencies](../compose.yaml)

The main Compose file includes the knowledge stack. The `migrate` job prepares schemas before the portal starts. The five long-running knowledge services use `unless-stopped`. The `vocabulary` profile runs the one-shot Athena import, and the `tracking` profile supplies an optional MLflow server. Back up the portal database, encrypted RustFS objects and key registry under the institutional recovery policy. For scientific search, back up PostgreSQL and the corresponding Qdrant collection together. The Neo4j projection can be rebuilt from the published catalogue and vocabulary. [Operational runbook](exploitation.md) · [Knowledge recovery](knowledge.md#neo4j-projection-and-recovery)

CI checks tenant isolation, image processing, model quarantine and cross-hospital training on synthetic data. Coverage is measured for lines and branches. The imaging workflow retains benchmark results by commit, including a paired augmentation experiment and a case-level classifier occlusion map. [Imaging benchmarks](benchmark.md) · [Verification and deployment status](verification.md) · [Coverage gates](../CONTRIBUTING.md#coverage) · [Security review](security-review.md) · [EU research governance](governance.md)

[Three-hospital encrypted aggregation and key custody](secure-aggregation.md).

[First visit](first-visit.md) · [Image annotation and assisted segmentation](image-annotation.md) · [Choose an installation mode](hospital-installation.md) · [Verification and limitations](verification.md)
