# Longitudinal counting benchmark

The benchmark runs the workshop’s counting code on fixed images and records which objects it finds, which it misses and how long the batch takes.

## Reproduce the public baseline

```sh
cd imaging
uv sync --locked --python 3.15.2
uv run --locked python -m benchmarks.count --baseline benchmarks/reference.json
```

Eight fields contain 18 annotated shapes in two classes, including an empty field, adjacent objects and overlapping tiles. A small Ultralytics detector was trained on separate synthetic images. The fixtures, annotations, architecture, frozen safetensors weights and baseline are versioned. The CPU run uses a warm-up followed by five measured passes by default. Change `--repeats` and `--threads` as needed.

| Metric | Definition |
| --- | --- |
| MAE | Mean absolute difference between predicted and annotated counts per field |
| Per-class MAE and macro-MAE | Error for each class across fields, then the mean across classes |
| Per-class bias | Mean signed difference between predicted and reference counts |
| Precision, recall, FP and FN | One-to-one, same-class matching in descending confidence order with box IoU of at least 0.5 |
| Median and p95 latency | Full batch read, inference, deduplication and output time after model loading and warm-up |

The versioned baseline found all 18 objects and one false positive, giving **0.125 objects per field** in MAE. Correct total counts can conceal a missed object and a false positive, so inspect both. The synthetic protocol measures software regressions. Use independent annotations from the target population to evaluate medical performance.

## Read the history

The imaging workflow runs on pushes and pull requests. It imports the latest available successful baseline-branch history, adds the tested commit and retains the `benchmark-comptage` artifact for 90 days. Each new artifact carries previous points forward. If prior artifacts have expired, the versioned reference supplies the baseline.

| File under `reports/benchmark/` | Contents |
| --- | --- |
| `run.json` | Per-class results, raw timings, versions, CPU, threads, commit, UTC time and data/weight hashes |
| `comparison.json` | Changes against a comparable previous commit and the frozen baseline |
| `history.json` | Historical points deduplicated by commit and protocol |
| `summary.md` | Human-readable results and regressions |

```sh
uv run --locked python -m benchmarks.count --history reports/benchmark/history.json --baseline benchmarks/reference.json
```

Quality comparisons require identical images, weights, resolution, tile overlap and thresholds. An MAE increase greater than 0.125, or a precision or recall decrease greater than 0.03, fails the gate. Changing the reference requires deliberately regenerating and reviewing the protocol. Timing comparisons require comparable machines, operating systems and thread counts. Shared-runner load may affect timings.

## Evaluate a private dataset

Annotate cases independently of inference. List classes in the checkpoint’s order and boxes in original image coordinates with exclusive right and bottom bounds. Each box is `[class, left, top, right, bottom]`. A 2D image has one plane.

```json
{
  "classes": ["cell", "marker"],
  "cases": [
    {"image": "field.png", "planes": [[[0, 12, 14, 30, 32], [1, 50, 42, 64, 56]]]}
  ]
}
```

```sh
uv run --locked python -m benchmarks.count --weights /site/count.pt --manifest /site/evaluation/manifest.json --tile 640 --overlap 128 --output /site/reports/counting
```

Keep private outputs on site. Reuse a previous `run.json` as the baseline for the same protocol. To compare different checkpoints, evaluate both on the same held-out cases and record the changed fingerprint. Split by patient and report hospital-specific results to examine differences between sites. [Metrics Reloaded](https://doi.org/10.1038/s41592-023-02151-z)

## Regenerate the synthetic checkpoint

From `imaging/`, run `uv run --locked python benchmarks/train_fixture.py`. With seed 274 it creates 96 training fields and 24 validation fields, trains the compact detector for 80 epochs and rewrites the synthetic weights in `benchmarks/`. Start a new measurement series when the weights change.
