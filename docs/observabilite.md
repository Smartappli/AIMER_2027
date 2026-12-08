# Literature search and experiment tracking

## Corpus and retrieval

The knowledge service indexes documents in PostgreSQL and vectors in Qdrant from timm, SMP and the scientific abstracts stored in `imaging/evidence/`. The architecture and paper tables in the tagged timm documentation identify model families. Every reference records whether it describes an architecture, a family, a weight variant or an evaluation method. A family paper may cover several models. [timm documentation](https://huggingface.co/docs/timm/)

The LangChain arXiv connector retrieves records by identifier. The PubMed connector retrieves reviewed PMIDs through Entrez EFetch. The PubMed allowlist and reuse information are in `imaging/tools/refresh_literature.py`. The corpus includes *The Medical Segmentation Decathlon* by Michela Antonelli and colleagues as an evaluation reference for segmentation. Article attribution and license information are recorded in `articles.json`. arXiv distributes descriptive metadata under CC0. [Article and license](https://pmc.ncbi.nlm.nih.gov/articles/pmid/35840566/) · [arXiv API terms](https://info.arxiv.org/help/api/tou.html)

Refresh from `imaging/` with network access.

```sh
uv run --locked --extra rag python tools/refresh_literature.py
uv run --locked --extra rag python -m workshop_ml.catalog
```

Local retrieval works offline. Live arXiv and PubMed discovery runs concurrently when enabled. [Retrieval and OMOP vocabulary](knowledge.md) LangChain retrieves model candidates and abstracts matching the research task. With `OLLAMA_URL` and `OLLAMA_MODEL` configured, the private generator receives selected passages. The service checks returned citation IDs against the candidate’s retrieved papers. Clinical performance requires a separate evaluation on the intended population.

## Langfuse traces

Set `LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` for the knowledge service. Restart it and search the **Scientific catalogue**. In Langfuse, open a `literature-rag` trace to see retrieval, synthesis, duration and the optional `local-generation` call. The callback exports stage names, match counts and public citation IDs. Free text, prompts, responses and image content stay outside the traces. [Langfuse observations](https://langfuse.com/docs/observability/overview)

## MLflow experiments

Set `MLFLOW_TRACKING_URI=http://mlflow:5000` in `.env` and start the tracking profile.

```sh
docker compose --profile tracking up -d --build mlflow portal alpha-worker beta-worker
```

Open [localhost:5000](http://localhost:5000). Each `aimer/tenant-<id>` experiment groups that tenant’s attempts. The worker receives the job’s tenant ID even when a hospital processes its team’s upload. Each attempt records task, PyTorch version, duration and final status. Segmentation records encoder, decoder, epochs and training loss. Flower records local evaluation loss by round. Counting records image and plane totals.

The local MLflow UI is for operators. Configure MLflow authentication and authorization or run a private server per institution before granting hospital users direct access. The `mlflow-data` volume holds tracking metadata. Images, checkpoints and case-level results stay in their designated storage. [MLflow Tracking](https://mlflow.org/docs/latest/ml/tracking/)

Set `MLFLOW_TRACKING_URI` in the benchmark process to log the public synthetic protocol in `aimer/benchmark/comptage`. It records the commit, protocol hashes, precision, recall, mean absolute error and latency. For a private manifest, set `MLFLOW_BENCHMARK_EXPERIMENT` to select the destination explicitly.
