# Literature search and experiment tracking

**English** · [Français](fr/observabilite.md) · [Nederlands](nl/observabilite.md) · [Deutsch](de/observabilite.md)

## Corpus and retrieval

The knowledge service indexes documents in PostgreSQL and vectors in Qdrant from timm, SMP and the scientific abstracts stored in `imaging/evidence/`. The architecture and paper tables in the tagged timm documentation identify model families. Every reference records whether it describes an architecture, a family, a weight variant or an evaluation method. A family paper may cover several models. [timm documentation](https://huggingface.co/docs/timm/)

The LangChain arXiv connector retrieves records by identifier. The PubMed connector retrieves reviewed PMIDs through Entrez EFetch. The PubMed allowlist and reuse information are in `imaging/tools/refresh_literature.py`. The corpus includes *The Medical Segmentation Decathlon* by Michela Antonelli and colleagues as an evaluation reference for segmentation. Article attribution and license information are recorded in `articles.json`. arXiv distributes descriptive metadata under CC0. [Article and license](https://pmc.ncbi.nlm.nih.gov/articles/pmid/35840566/) · [arXiv API terms](https://info.arxiv.org/help/api/tou.html)

Refresh from `imaging/` with network access.

```sh
uv run --locked --extra rag python tools/refresh_literature.py
uv run --locked --extra rag python -m workshop_ml.catalog
```

Catalogue search works offline. With live discovery enabled, the catalogue, arXiv and PubMed agents search in parallel. The evidence agent matches publication IDs across sources and checks stored study cards against their approved copies. A paper found by a user’s live search appears in the response. The background watch independently discovers papers for its configured topics and queues them for ingestion. PDF search reads passages from indexed watch entries. A paper needs a reviewed study card before its findings can support a recommendation. Set `OLLAMA_URL` to enable local ranking with the default `medgemma2:26b` model. Set `OLLAMA_MODEL` to use another installed model. For RAG, `generation_status=applied` means the selected model cited a matching publication ID. The adviser separately checks the study evidence. Read the study card to confirm the population. [Retrieval and OMOP vocabulary](knowledge.md#verify-a-running-search)

## Langfuse traces

Set `LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` for the knowledge service. Recreate that service and search the **Scientific catalogue**. In Langfuse, open a `literature-rag` trace for a recommendation or `literature-search` for a retrieval-only request. The spans report stage durations, source availability, match counts and public citation IDs. A recommendation also exposes whether private generation contributed. The callback omits query text, prompts, generated text and images. [Langfuse observations](https://langfuse.com/docs/observability/overview)

A successful methods question produces a `cag-agent` span with `route=cag` and `generation_status=applied`. A failed CAG attempt falls back to `literature-rag` with `cag_status`. CAG and optional graph and vector reads share the same request budget, including the encoder and PDF searches. The trace exports bounded statuses and counts. Prompts, guide passages and private KB content stay outside the metadata.

## MLflow experiments

Set `MLFLOW_TRACKING_URI=http://mlflow:5000` in `.env` and start the tracking profile.

```sh
docker compose --profile tracking up -d --build mlflow portal alpha-worker beta-worker gamma-worker
```

Open [localhost:5000](http://localhost:5000). Each `aimer/tenant-<id>` experiment groups runs recorded for that tenant. The worker receives the job’s tenant ID even when a hospital processes its team’s upload. The worker logs the task and PyTorch version at startup. Segmentation also logs the encoder, decoder, epochs and training loss. Flower logs local evaluation loss by round. Counting logs image and plane totals.

If MLflow fails before creating a run, the worker logs a warning and continues without one. If it creates the run but cannot log the initial parameters, it tries to mark that run `FAILED` and continues the attempt without tracking. Later failures to write metrics, duration, resource samples or the final status also produce warnings. The run can remain visible with incomplete data or an outdated status.

The local MLflow UI is for operators. Configure MLflow authentication and authorization or run a private server per institution before granting hospital users direct access. The `mlflow-data` volume holds tracking metadata. Images, checkpoints and case-level results stay in their designated storage. [MLflow Tracking](https://mlflow.org/docs/latest/ml/tracking/)

Set `MLFLOW_TRACKING_URI` in the benchmark process to log the public synthetic protocol in `aimer/benchmark/comptage`. It records the commit, protocol hashes, precision, recall, mean absolute error and latency. For a private manifest, set `MLFLOW_BENCHMARK_EXPERIMENT` to select the destination explicitly.

The three-hospital replay logs each successful execution to `aimer/benchmark/poisoning`. Compare `subtle.detection.rate`, `coordinated.detection.rate` and `rounds.false_positive.rate` together with their `.total`, `.low95` and `.high95` siblings. The `series` parameter identifies the cohort and policy, and `step_N_commit` identifies each historical point. A tracking write failure fails the benchmark. [Reproduce the cohort and open the tracking UI](benchmark.md#three-hospital-poisoning-detection)

## Worker resources and network traffic

Open the owner’s imaging workshop to see the latest sample beside each job. Workers send measurements with progress, heartbeat and terminal updates using the current lease. When tracking is active, the worker sends a batch of resource measurements on each 30-second heartbeat and a final snapshot for successful and failed attempts. An unavailable MLflow server can leave gaps. The step is elapsed seconds in that attempt. The benchmark artifacts include their own local resource snapshot and fields processed per second. [Worker sampling](../imaging/workshop_ml/resources.py) · [Portal job updates](../website/jobs.py)

| Measurement | Scope and interpretation |
| --- | --- |
| Elapsed time and CPU | Wall seconds, process CPU seconds and average CPU use since the attempt began. Multiple active CPU cores can give a value over 100%. |
| RAM | Current resident set and highest sampled resident set in MiB. The process is sampled every second and when a report is sent. Very short spikes can occur between samples. |
| GPU and NPU | The job records the assigned device, memory allocated by its PyTorch process and the attempt's peak in MiB when the runtime exposes them. Hardware utilization is a device-wide percentage and may include other applications. Unsupported counters are omitted. MLflow records the device as a run parameter and numeric counters with the final snapshot. |
| Storage | Total, used and free GiB on the filesystem containing the worker’s temporary directory. Where the operating system exposes them, process read and write counters give transferred MiB over the attempt. Capacity is shared with other users of that filesystem. |
| Network | Application bytes received for job inputs, checkpoints, contributions and Orthanc responses, plus result bytes handed to the HTTP transport. Totals exclude transport overhead, portal control requests and Flower’s native gRPC traffic. An interrupted upload can include bytes the server never acknowledged. |

The portal accepts resources only from the scoped worker with the current lease and starts a fresh sample on retry. Metrics contain numbers only. The owner’s **Workspace activity** page lists time, user ID, named action, HTTP result and elapsed milliseconds. Actions are scoped to the current hospital or team. Progress polling and service API calls are excluded. The journal stores no image, query text, invitation token, request body or full URL. Set the institution’s access, export and retention policies for these audit records. [Workspace journal](../website/activity.py) · [Medical-object access](medical-records.md)
