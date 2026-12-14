# AIMER 2027 · Medical imaging research workshop

[![Qdrant 1.20.3](https://img.shields.io/badge/Qdrant-1.20.3-DC244C)](compose.knowledge.yaml) [![Neo4j Community 5.26.35](https://img.shields.io/badge/Neo4j%20Community-5.26.35-1674A5)](compose.knowledge.yaml)

[![Django checks](https://github.com/Smartappli/AIMER_2027/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Smartappli/AIMER_2027/actions/workflows/ci.yml) [![Imaging tests and benchmarks](https://github.com/Smartappli/AIMER_2027/actions/workflows/imaging.yml/badge.svg?branch=main)](https://github.com/Smartappli/AIMER_2027/actions/workflows/imaging.yml) [![Coverage gate — 85% of lines and branches](https://img.shields.io/badge/coverage%20gate-%E2%89%A585%25-276749)](CONTRIBUTING.md#coverage) [![Imaging Python 3.15.2](https://img.shields.io/badge/imaging%20Python-3.15.2-3776AB)](imaging/pyproject.toml) [![PostgreSQL 19](https://img.shields.io/badge/PostgreSQL-19-4169E1)](compose.yaml) [![License — AGPL v3](https://img.shields.io/badge/license-AGPL%20v3-62397E)](LICENSE)
[![Retrieval benchmark — Recall@5 and MRR@5](https://img.shields.io/badge/retrieval_benchmark-Recall%405_%C2%B7_MRR%405-285866)](docs/knowledge.md#compare-retrieval-over-time) [![Daily Dependabot updates](https://img.shields.io/badge/Dependabot-daily-0755AD)](.github/dependabot.yml) [![Portal languages — EN, FR, NL and DE](https://img.shields.io/badge/portal_languages-EN_%C2%B7_FR_%C2%B7_NL_%C2%B7_DE-326555)](https://smartappli.github.io/AIMER_2027/en/)

AIMER2027 gives physicians and researchers at hospitals, research centers and universities a private medical imaging workspace. Clinical departments, laboratories and faculties can run their own teams. Train a segmentation model on paired images and masks, count objects in tissue images, or find the paper behind a model. The interface supports English, French, Dutch and German. [Explore the three workspaces](https://smartappli.github.io/AIMER_2027/en/)

New to imaging research? [Try a worked example](docs/first-visit.md) or [paint a mask, select a region and count objects](docs/image-annotation.md) with the built-in synthetic image. Hospital operators can [compare installation modes](docs/hospital-installation.md) and [configure encrypted three-site averaging](docs/secure-aggregation.md).

**Can a detector miss a nucleus and still get the count right?** Adjust a simulated detector’s threshold on a BBBC039 image. Or [compare three planes of a microscopy image](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/planes) and find the one with the most bright pixels.

Try 32 hands-on labs in [English](https://smartappli.github.io/AIMER_2027/drift-lab.html#en/swap), [français](https://smartappli.github.io/AIMER_2027/drift-lab.html#fr/swap), [Nederlands](https://smartappli.github.io/AIMER_2027/drift-lab.html#nl/swap) or [Deutsch](https://smartappli.github.io/AIMER_2027/drift-lab.html#de/swap). Start anywhere and download one Markdown notebook of the labs you’ve passed. To work offline, open `docs/drift-lab.html`. Without JavaScript, choose a language and open one of the four HTML guides to read the exercises and expand the worked solutions. Reproduce the results in Python with the guides to [labs 1–8](docs/drift-lab.md), [labs 9–16](docs/more-labs.md), [labs 17–24](docs/advanced-labs.md) and [labs 25–32](docs/audit-labs.md).

| Research task | What you can do |
| --- | --- |
| Segment a structure | Apply the same spatial transforms to an image and its mask with Albumentations. Train a timm encoder with a Segmentation Models PyTorch decoder. |
| Count individual objects | Use an Ultralytics detector or instance segmenter. Inspect counts by class, plane and image alongside each detection’s coordinates and confidence. |
| Train with other hospitals | Invite sites to start from a shared checkpoint. Each can keep a private adaptation, or the sites can pass one model along in an agreed order. A separate Flower FedAvg workflow averages concurrent local updates. |
| Choose a model | Search a PostgreSQL and Qdrant catalogue, follow OMOP/SNOMED CT evidence paths in Neo4j, and query arXiv and PubMed in parallel. Each link identifies its relationship to the architecture or weight variant. |
| Follow an experiment | Owners see progress and download completed results on their own subdomain. Operators can use MLflow for experiments and Langfuse for the literature search. |

## Run the workshop

For an institution, open `install-hospital.cmd` on Windows or `install-hospital.command` on macOS and Linux. The graphical assistant can deploy an independent portal or connect a compute node to an existing hospital. [Hospital installation guide](docs/hospital-installation.md)

The following steps launch the three-institution demonstration.

1. Install Docker with Compose. Copy `.env.example` to `.env` and set the independent service credentials as described in the [installation guide](docs/exploitation.md#start-with-docker).
2. Start the services and create the public administrator. The second command prompts for a password.

```sh
docker compose up -d --build
docker compose exec portal python manage.py initialize_workshop --email admin@example.org
```

3. Open the [central administration](http://localhost:8000/admin/). Create an active owner account, open **Website → Institutions → Add** and choose **Hospital**, **Research center** or **University**. The example workers serve `alpha.localhost`, `beta.localhost` and `gamma.localhost`. Each institution can create teams with their own subdomains, members and jobs.

To compare research models, open **Scientific catalogue** on an institution’s dashboard. Describe what you want to measure, select the image format and annotations, and choose a reading perspective. **Models to compare** links each candidate to a reviewed study and its cited passages. For example, compare U-Net and U-Net++ on colonoscopy images and inspect which external validation the authors reported. Live arXiv and PubMed search can supplement the reading list. [Choose models for a study](docs/knowledge.md#choosing-models-for-a-study)

## Share a model between hospitals

In **Imaging workshop → Cross-institution studies**, the owner selects a completed training run, chooses a mode and invites institutions by domain. Each invited owner selects a dataset on their own worker and the number of local epochs.

- **Individual versions** gives B and C the same starting weights. Each hospital owns its resulting model and can share it in a later study.
- **Successive shared model** sends A’s weights to B, then B’s trained weights to C. The originator and invited sites can download the final version.
- **Flower federated averaging** trains the same model at each site for a round. AIMER2027 weights the updates by the number of local training examples, then distributes the aggregate for the next round.

The portal exchanges model tensors. Study images, masks and detection labels stay on the participating worker. [Study setup and dataset formats](docs/federation.md)

## Documentation

Read the workshop guides in [English](docs/README.md), [français](docs/fr/README.md), [Nederlands](docs/nl/README.md) or [Deutsch](docs/de/README.md). Each guide links to the same topic in the other languages.

| Guide | Contents |
| --- | --- |
| [Workshop architecture](docs/architecture.md) | Service and data-flow diagrams, tenant boundaries, model release and scientific search |
| [Hospital installation assistant](docs/hospital-installation.md) | Deploy an independent portal or connect a compute node to an existing hospital |
| [Virtual presenters](docs/scientific-avatars.md) | Choose a medical presenter and listen to scientific results using a local voice |
| [Scientific review and action plan (French)](docs/plans/validation-scientifique.fr.md) | Data separation, evaluation by patient, annotation and limits of the evidence |
| [Verification and deployment status](docs/verification.md) | Tested research workflows, catalogue coverage and evidence still needed at each institution |
| [Workshop guide](docs/workshop.md) | Hospitals and teams, supported image formats, segmentation, counting and literature search |
| [Multi-agent scientific search](docs/knowledge.md) | Run a research query, inspect agent availability, trace citations, import Athena and evaluate recommendations across three hospitals |
| [Workspace knowledge bases](docs/knowledge.md#workspace-knowledge-bases) | Curate personal, group or institution-wide research sources and get private answers with passage citations |
| [Native platforms and PR checks](docs/native-platforms.md) | Which browser, CPU imaging and worker-metrics checks run on each of the seven GitHub-hosted runners, and how to reproduce a failure |
| [Installation and operations](docs/exploitation.md) | Containers, ASGI, RustFS, configuration, troubleshooting and HTTP routes |
| [Cross-hospital training](docs/federation.md) | Individual and successive studies, local data and Flower FedAvg |
| [Imaging benchmarks](docs/benchmark.md) | Reproduce the classification, counting, segmentation and box-localization benchmarks, track quality over time and evaluate private count annotations |
| [Three-hospital poisoning benchmark](docs/benchmark.md#three-hospital-poisoning-detection) | Track detection of subtle and coordinated incidents and false alerts in MLflow |
| [Practice workshop and model validation](docs/model-validation.md) | Try three synthetic exercises, interpret local explanations, trace quarantine decisions and inspect longitudinal results |
| [Encrypted medical records](docs/medical-records.md) | Configure institutional keys, audit access, rotate keys and rehearse recovery |
| [Orthanc connector](docs/orthanc.md) | Count instances in an authorized hospital DICOM series without moving the source images to the portal |
| [Security review](docs/security-review.md) | Review findings, regression evidence and outstanding deployment checks |
| [EU research governance](docs/governance.md) | Review FAIR evidence, Belgian health-data safeguards and the applicability of six EU instruments |
| [Literature and experiment tracking](docs/observabilite.md) | Corpus provenance, LangChain, Langfuse and MLflow |
| [Contributing](CONTRIBUTING.md) | PostgreSQL integration tests, coverage thresholds and local quality checks |
| [Illustrated portal tour](https://smartappli.github.io/AIMER_2027/en/) | Membership and permissions with fictional organizations |

## Questions and security reports

Ask about installation, imaging workflows or choosing a model in [GitHub Discussions](https://github.com/Smartappli/AIMER_2027/discussions). To report a suspected vulnerability privately, follow the [security reporting guide](.github/SECURITY.md).

## License

AIMER2027 is licensed under AGPL-3.0-only. Imported checkpoints and hospital datasets retain their own licenses and provenance. [Repository license](LICENSE) · [Ultralytics licensing](https://www.ultralytics.com/license)
