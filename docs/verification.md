# Workshop verification and deployment status

**English** · [Français](fr/verification.md) · [Nederlands](nl/verification.md) · [Deutsch](de/verification.md)

This record covers the EU research workshop on 8–9 December 2026. All benchmarks and three-hospital test cases used synthetic data. Corpus counts refer to the installed catalogue at verification time.

| Area | Evidence and scope |
| --- | --- |
| Institutions and teams | The public administrator provisions hospitals, research centres and universities. Each can have several team tenants with independent subdomains, owners, members and permissions. Django integration tests exercise Alpha, Beta and Gamma, separate teams, invitations, owner-only progress, action logging and scoped worker leases. [Workspace guide](workshop.md) · [Hospital and team tests](../website/test_teams.py) |
| Runtime and dependencies | The portal and imaging service have separate `pyproject.toml` and `uv.lock` files. The portal targets Python 3.15 and imaging pins 3.15.2, including CI. The stack uses Granian ASGI, PostgreSQL 19, RustFS, django-tenants, django-tenant-users and tenant-schemas-celery. [Architecture](architecture.md) · [Runtime and local subdomains](exploitation.md) |
| Repository quality | Prek runs lock checks, Ruff, mypy, djLint and django-upgrade. Pre-push runs the Django suite and coverage.py. Main requires the prek, three-hospital Django and imaging/counting checks. CI enforces 90% on lines and branches separately. Dependabot checks daily, with conditional auto-merge for compatible minor and patch updates. The repository is AGPL-3.0. [Checks and contribution guide](../CONTRIBUTING.md) · [Update schedule](../.github/dependabot.yml) · [License](../LICENSE) |
| Imaging and performance | Tests exercise 2D and sliced medical images, SMP segmentation with timm encoders, joint Albumentations transforms and Ultralytics instance counting. The benchmark trains a separate three-class timm classifier. CI compares seeded training augmentation with an unaugmented control on the same held-out cases. Per-class metrics, latency, throughput and resource samples are available in the artifacts. [Benchmarks and reference scores](benchmark.md) · [Orthanc workflow](orthanc.md) |
| Cross-hospital training | Institutions can train a shared model on their own data and keep individual results, transfer successive checkpoints or participate in Flower averaging. The native gRPC test uses three hospital processes. The release service checks provenance, influence, independent performance and aggregate reconstruction. Suspect checkpoints enter quarantine and alerts are queued for MLflow. [Study workflows](federation.md) · [Release policy and quarantine](model-validation.md) |
| Model explanations and practice | The workshop offers synthetic exercises and contextual help in English, French, Dutch and German. Segmentation supports ROI occlusion on a reviewed model, counting returns per-instance positions and confidence, and the synthetic classifier exports fixed-class occlusion maps. The benchmark measures software behaviour on synthetic fields. Clinical validation needs the study’s intended patients, devices and external sites. [Practice, explanations and validation](model-validation.md) |
| Scientific retrieval | PostgreSQL holds catalogue documents, evidence passages and OMOP vocabulary. Qdrant supplies vector retrieval, and Neo4j projects evidence and vocabulary relationships for graph-assisted search. A live search for `polyp segmentation` returned eight catalogue hits, four arXiv results and four PubMed results. Both blinded ranking methods returned three candidates. The agents, input/output checks and source statuses are inspectable. [Knowledge architecture, agents and evaluation](knowledge.md) |
| Sources and evidence gaps | The timm 1.0.32 test build contains 3,510 model entries and 231 bibliography records. Every model has a citation. TinyNeXt uses the publisher DOI listed by timm. Other references can describe a model, a shared family, a weight variant or an evaluation method. Seven reviewed model–study cards cover four distinct catalogue models and five papers. Population, annotations, metrics and external validation depend on reviewed evidence. Dedicated studies for the remaining models are open curation work. [Bibliography refresh](knowledge.md#updating-the-timm-bibliography) · [Blinded evaluation](knowledge.md#three-hospital-blinded-evaluation) |
| Semantic vocabulary | The installed Athena import contained 6,475,446 OMOP concepts and a published SNOMED vocabulary. Authorized institutions must obtain and maintain their own vocabulary licenses. Public fixtures are synthetic. [Athena import and vocabulary verification](knowledge.md) |
| Monitoring and key custody | Owners see scoped job resources and user actions. MLflow training, benchmark and quarantine paths, and Langfuse tracing, have automated tests. The local knowledge-only verification ran with Langfuse and optional private generation disabled. Medical records use AES-256-GCM, ML-KEM-768, HKDF-SHA-384 and ML-DSA-65 with institutional keys. Integration tests exercise tampering, tenant isolation, rotation, revocation and restoration using a test KMS. [Monitoring](observabilite.md) · [Cryptographic architecture](architecture.md#how-medical-records-are-encrypted-and-signed) |

Private knowledge-base integration tests exercise three hospitals, personal and group access, membership revocation, keyed PostgreSQL and Qdrant retrieval, exact citations and withdrawal during a vector outage. The scope of the public bibliography and the scope of each private research base are evaluated independently. [Private retrieval and source management](knowledge.md#workspace-knowledge-bases)

## Dependency snapshot

Prek checks both lockfiles, detects private keys and runs `uv audit --locked` for the portal and imaging whenever the corresponding manifest or lockfile changes. `prek run --all-files` runs both advisory checks. On 9 December 2026 they found no known vulnerability in 65 portal packages and 243 imaging packages. The imaging audit also flagged the archived LangChain Community package used for the arXiv and PubMed connectors.

The 9 December check of 47 direct dependencies updated Ultralytics to 8.4.231 and xmltodict to 1.1.1. Flower 1.45.0 requires Starlette below 1.4, so the imaging lock uses 1.3.1. The Linux imaging job also checks the native aggregation helper with Go’s govulncheck.

The imaging environment uses Python 3.15.2. The Compose deployment pins PostgreSQL 19, Qdrant 1.20.3 and Neo4j Community 5.26.35. [Compose](../compose.knowledge.yaml) · [uv.lock](../imaging/uv.lock)

## What remains the institution’s responsibility

Before using patient data, provision and enroll production KMS keys, test recovery with the institution’s own custodians, configure access and retention for audit records and telemetry, and validate each model for its intended population. Some scientific recommendations have family-level references only. The evidence card identifies what has been reviewed for the specific model and study. Cross-hospital blinded evaluation records research judgments independently of model release.

The governance register maps FAIR, CRA, DORA, NIS2, the AI Act, the Data Act, the Data Governance Act and Belgian health-data obligations to available evidence and accountable decisions. Legal applicability, operational sign-off and clinical validation remain deployment-specific. [Governance register](governance.md) · [Security review](security-review.md) · [Key recovery procedure](medical-records.md)

[Three-hospital encrypted aggregation and key custody](secure-aggregation.md).

## What the current checks demonstrate

| Question | Evidence and limits |
| --- | --- |
| Can a beginner use the editor? | Chrome exercises the synthetic image, assisted selection, mask export/import, undo and normalized counting boxes. A separate DICOM test checks pixel orientation. Annotations can be saved on the workstation. Collaborative case assignment, multi-class boxes and 3D contour editing are outside the current editor. |
| Can all three hospitals train privately? | The native Flower integration test trains on separate local synthetic images for two rounds. It checks matching global weights, three consents and a signed release receipt. Negative tests cover invalid provenance, a missing reviewer, replay and aggregate mismatch. The evaluators are trusted. Clinical efficacy and post-quantum certification require separate evidence. |
| What does the installer verify? | The local rehearsal created a standalone hospital and attached another worker over HTTPS with a private CA. Chrome checks both modes and four languages. The medical-storage integration uses a test key service. Production DNS, physical accelerator access and a hospital’s real KMS or HSM must be tested at that hospital. |
| What can a literature recommendation prove? | It can point to published passages, known limitations and independent evaluations. Missing study-level annotations and external validation stay visibly unknown. PDF acquisition uses permitted direct sources. A citation alone does not establish suitability for a patient. |

The three-site synthetic benchmark detected 31 of 48 incidents (64.6%) and flagged 10 of 48 clean rounds (20.8%). It detected 19 of 36 subtle incidents and 19 of 24 coordinated incidents. The two groups overlap. A passing regression check preserves the recorded behavior. Missed incidents and false alerts both require independent evaluation on the intended population.

The secure transport test uses a small convolutional network and two TLS rounds. Separate tests train the timm/SMP network and check normalization buffers. A hospital must still measure time, memory, bandwidth and model quality with its full-size model and its own hardware.

[Annotation](image-annotation.md) · [BGV / Flower](secure-aggregation.md) · [MLflow](observabilite.md) · [FAIR / CRA / DORA / NIS2 / AI Act](governance.md)
