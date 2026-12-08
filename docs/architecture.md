# Workshop architecture

AIMER2027 lets physicians and researchers submit imaging jobs to an institution, train a shared model on several hospitals’ datasets and trace a model recommendation back to a paper. These activities have different data paths. An uploaded image enters encrypted object storage. A federated training image or an Orthanc slice is read at the participating site. A literature query uses the scientific catalogue and approved public research terms. [Workshop guide](workshop.md)

## Service map

The diagram shows which component initiates a request. The hospital group is repeated for Alpha, Beta and Gamma. Dotted lines show the optional native Flower deployment. Compose runs these roles together for development. An institutional deployment supplies its own site mounts, credentials, network boundaries and TLS. [Deployment configuration](../compose.yaml) · [Installation and operations](exploitation.md)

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
    worker -.->|round updates| flower
    flower -.->|evaluate| review
    portal -->|research query| search
```

The storage box represents two entry points to the same encryption code. The portal handles browser uploads and downloads in process. Workers and the release service use the separately served `object-gateway` with a signed, expiring grant for one object and HTTP method. The portal and gateway record access outcomes in PostgreSQL. [Storage adapter and gateway](../website/medical_storage.py) · [Key custody and recovery](medical-records.md)

## Tenants and authority

The public domain serves central administration. A hospital, research center or university has its own subdomain and PostgreSQL schema. A department, laboratory or faculty can have a child workspace with its own owner and members. For example, `radiology.alpha.localhost` and `alpha.localhost` can give the same person different permissions. `django-tenants` selects the schema from the host. `django-tenant-users` shares the account identity and resolves permissions in the selected workspace. Sessions are tenant-specific. [Django configuration](../AIMER2027/settings.py) · [Institutions, departments and teams](workshop.md#institutions-departments-and-teams)

The shared portal tables hold the tenant registry, imaging jobs, cross-institution studies and blinded ballots. Jobs carry their owning tenant. Study membership and ballot assignments govern access across sites. A member can search the catalogue. The workspace owner submits jobs, sees progress and downloads authorized results. The imaging queue lives in PostgreSQL. The tenant-aware Celery application is available for separately configured tasks. [Portal models](../website/models.py) · [Job leases and worker scope](../website/jobs.py)

## From an image to a result

1. **Submit.** For an upload, the portal seals the image and any mask before writing to RustFS. Each object gets an AES-256-GCM key. Institutional ML-KEM-768 keys and HKDF-SHA-384 protect the document key, and ML-DSA-65 signs the envelope. For a mounted study, the owner selects a site dataset. For Orthanc counting, the portal seals a retrieval descriptor and the authorized worker fetches the DICOM instances at its site. [Encrypted records](medical-records.md) · [Orthanc connector](orthanc.md)
2. **Claim.** A worker authenticates to the portal with its tenant host and bearer token. A PostgreSQL row lock assigns one eligible job, lease and attempt. The worker sends heartbeats and completed/total steps. The owner’s progress bar polls `/workshop/progress/`. An expired lease allows a fresh attempt with its own output key. A parent worker can process eligible team uploads. A mounted team dataset requires the team’s own worker. [HTTP contracts](exploitation.md#http-contracts)
3. **Compute.** For binary segmentation, Albumentations transforms each image and mask together and PyTorch trains an SMP decoder with a timm encoder. For counting, Ultralytics processes image tiles and the worker merges overlapping detections into source-plane coordinates. Case-level segmentation explanations can be generated locally from a reviewed checkpoint and aligned image/mask pair. [Imaging workflows](workshop.md) · [Local explanations](model-validation.md#explain-a-case-locally)
4. **Return.** A completed counting job exposes its verified JSON report to the owner. A training job freezes the candidate checkpoint for independent review. A research user can follow the decision and the model’s validation history from the same workspace. [Model validation](model-validation.md)

## Cross-institution training and release

| Study mode | Where the next model comes from |
| --- | --- |
| Individual adaptations | Each invited site trains its own version from the same approved seed. |
| Successive training | The next site receives the previous site’s released checkpoint. |
| Portal-managed FedAvg | Sites train from the same round seed. The organizer’s worker aggregates the approved updates, and the portal schedules the next round. |
| Native Flower gRPC | The optional `federation` profile runs a separate coordinator for the segmentation workflow. Enrolled workers exchange round parameters and example counts with it. |

Training images and annotations remain on their site mounts for these studies. Each of the three evaluators uses a separately enrolled holdout. The release controls check training provenance, update integrity and influence, independent performance, and aggregate reconstruction where applicable. A pending review prevents distribution. Quarantine blocks download and onward training. The service journals the alert on the `quality-audit` volume for delivery to MLflow when tracking is available. [Study setup and transports](federation.md) · [Four release controls](model-validation.md#four-release-controls)

## Scientific search and evidence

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
    answer["Candidates, citations and source status"]
    pg --> cat
    qd --> cat
    neo --> cat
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

## Operations and verification

The main Compose file includes the knowledge stack. The `migrate` job prepares schemas before the portal starts. The five long-running knowledge services use `unless-stopped`. The `vocabulary` profile runs the one-shot Athena import, and the `tracking` profile supplies an optional MLflow server. Back up the portal database, encrypted RustFS objects and key registry under the institutional recovery policy. For scientific search, back up PostgreSQL and the corresponding Qdrant collection together. The Neo4j projection can be rebuilt from the published catalogue and vocabulary. [Operational runbook](exploitation.md) · [Knowledge recovery](knowledge.md#neo4j-projection-and-recovery)

CI checks tenant isolation, image processing, model quarantine and cross-hospital training on synthetic data. Coverage is measured for lines and branches. The imaging workflow retains benchmark results by commit so researchers can distinguish a change in model output from a change in execution time. [Imaging benchmarks](benchmark.md) · [Coverage gates](../CONTRIBUTING.md#coverage) · [Security review](security-review.md) · [EU research governance](governance.md)
