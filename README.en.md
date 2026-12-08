# AIMER2027

The [English project README](README.md) contains the quick start, research workflows and documentation.

## Local setup

Follow the [Docker setup](README.md#run-the-workshop) or the [installation and operations guide](docs/exploitation.md). The imaging service uses Python 3.15.2.

Try a model-selection query on the hospital dashboard, inspect the cited study and check which retrieval agents answered. [Scientific catalogue walkthrough](docs/workshop.md#search-the-scientific-catalogue) · [Service status and optional generation](docs/knowledge.md#verify-a-running-search)

## Reproduce the counting benchmark

```sh
cd imaging
uv sync --locked --python 3.15.2
uv run --locked python -m benchmarks.count --baseline benchmarks/reference.json
```

The [benchmark guide](docs/benchmark.md) explains the annotations, quality thresholds and timing measurements.
