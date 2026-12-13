# Longitudinal imaging benchmarks

**English** · [Français](fr/benchmark.md) · [Nederlands](nl/benchmark.md) · [Deutsch](de/benchmark.md)

Use the imaging benchmarks to check whether a code change alters predictions on known images. For the separate evaluation of text and table extraction from research papers, see the [PDFium and Docling comparison](pdf-extraction.md).

To review the evidence behind a synthesis, freeze the answers and ask two readers to rate them independently. The [local citation review](plans/decisions-atelier.fr.md) separates support for a statement from the usefulness of each cited passage. Missing ratings, uncited statements and questions without answers remain visible. Keep the forms on site.

The imaging benchmarks run offline on CPU with the locked dependencies. Each checks a different aspect of a prediction. Classification assigns one label to an image. Segmentation identifies the foreground pixels. Counting measures how many objects the detector finds. Localization measures how closely their boxes match the annotations. Whole-image classification runs from the command line and in CI. The portal lists classification models in the scientific catalogue. [Workshop architecture](architecture.md#from-an-image-to-a-result)

## Segmentation and classification

```sh
cd imaging
uv sync --locked --python 3.15.2
uv run --locked python -m benchmarks.vision --baseline benchmarks/vision_reference.json
```

Each run trains on 24 generated fields and evaluates 18 separate fields, six each for empty background, a cell and a marker. Separate seeds generate the two sets. The masks come from the shape annotations. Both tasks use the workshop's Albumentations image/mask preprocessing. The segmentation benchmark trains the workshop's SMP U-Net with a timm ResNet18 encoder. The whole-image classifier trains a timm ResNet18 with group normalization and three outputs. Both start from seeded weights, run five epochs on one CPU thread and use the held-out fields only for evaluation.

| What the score captures | Frozen synthetic reference | Gate against the reference and the previous comparable commit |
| --- | ---: | --- |
| Mean foreground Dice / IoU across nonempty reference masks | 0.9494 / 0.9040 | Maximum absolute drop of 0.04 / 0.05 |
| Fraction of empty reference images with any predicted foreground | 0 / 6 | Any increase fails |
| Whole-image accuracy / balanced accuracy / macro-F1 | 1.0 / 1.0 / 1.0 | Maximum absolute drop of 0.04 for each |

Balanced accuracy averages per-class recall. Macro-F1 gives each class equal weight and penalizes an unpredicted class. The confusion matrix lists actual classes by row and predicted classes by column in the order `empty`, `cell`, `marker`. These small synthetic tasks make software changes measurable. Assess medical performance separately on an independent target population.

The `benchmark-segmentation-classification` Actions artifact contains `run.json`, `comparison.json`, `history.json` and `summary.md` from `reports/segmentation-classification/`. It records the commit, software versions, hardware, split fingerprints and training recipe. Timings cover full-batch inference after warm-up, with median, p95 and individual samples. Compare timings on matching hardware. A different evaluation fingerprint or recipe requires a reviewed reference. Pass `--history path/to/history.json` to reproduce a longitudinal comparison. [Frozen reference](../imaging/benchmarks/vision_reference.json)

### Compare training augmentation and explain a prediction

Run both commands from `imaging/` on the same commit. The first is the control. The second uses a separately versioned reference and writes its results under `augmentation/`.

```sh
uv run --locked python -m benchmarks.vision --baseline benchmarks/vision_reference.json --explain-case 1
uv run --locked python -m benchmarks.vision --augmentation --control reports/segmentation-classification/run.json --baseline benchmarks/augmentation_reference.json --explain-case 1
```

The treatment applies one seeded training view per field using a translation of up to 8% plus optional brightness and contrast changes. The image and its mask share the same spatial transform. Masks use nearest-neighbour interpolation. The original cases, held-out images, class labels, initialization and epoch count are identical between arms. CI retains both histories and the paired change in the quality scores. On the synthetic reference, Dice moved from 0.9494 to 0.9510 and IoU from 0.9040 to 0.9067. Both classifiers labelled 18 of 18 fields correctly. Performance on a patient population needs a separate evaluation with clinically appropriate transforms. [Augmented reference](../imaging/benchmarks/augmentation_reference.json) · [Training transforms](../imaging/workshop_ml/training.py)

Each `run.json` includes pooled pixel precision, sensitivity and specificity, and precision, sensitivity, specificity, F1 and support for each classifier class. Precision is recorded as zero when a class has no predictions. Per-class specificity uses all other classes as negatives. Inspect the confusion matrix alongside these scores. The warmed median batch time gives throughput in fields per second. CPU, RAM and temporary-filesystem measurements are recorded alongside model quality. [Resource definitions](observabilite.md#worker-resources-and-network-traffic)

`--explain-case 1` selects the second held-out field. The `class-explanation/` directory contains the field, its occlusion map and the measured probability changes for the original predicted class. [How to interpret the explanation](model-validation.md#explain-a-case-locally)

## Low-contrast images and tiled object localization

Two reports in each pull request test different ways a prediction can go wrong. Low contrast can blur an object’s boundary or change its predicted class. A detector can return the right count and still put a box in the wrong place. Both reports use synthetic fields. Clinical performance requires a separate study.

`benchmark-low-contrast` trains a ResNet-18 classifier and a U-Net segmenter on 24 fields. It evaluates them on 18 other fields, six per class, with contrast reduced to 60% around mid-grey. For classification, read the confusion matrix and macro F1 to see which classes the model confuses. The multiclass Brier score also accounts for the probabilities it assigns. For segmentation, read Dice and IoU for mask overlap and boundary F1 for contours within one pixel. In addition to the usual checks, CI fails if Brier rises by more than 0.05 or boundary F1 falls by more than 0.05.

`benchmark-localization` runs a fixed YOLO detector on eight fields containing 18 annotated objects in total. One field is empty. The detector uses 128-pixel tiles with 64 pixels of overlap. Each detection can match one reference of the same class. The benchmark repeats the matching independently at IoU 0.50 and 0.75.

| Measure | Regression that fails CI |
| --- | --- |
| Precision or recall at IoU 0.75 | Drop greater than 0.05 |
| Mean box IoU for matches at 0.50 | Drop greater than 0.03 |
| Mean distance between box centres for matches at 0.50 | Increase greater than 0.5 pixels |
| Mean absolute count error within each group (0, 1–2 or 3+ objects) | Increase greater than 0.5 objects |

For the low-contrast gate the default reference comes from GitHub’s AMD EPYC runner. The reference file also records the Intel workstation measurement. Historical comparisons use the same CPU configuration and library versions because retraining the U-Net can change the contours across processors.

Run both from `imaging/`. GitHub Actions retains the reports and their history for 90 days. Timings are informational.

```bash
uv run --locked --extra rag python -m benchmarks.vision --low-contrast --baseline benchmarks/contrast_reference.json
uv run --locked --extra rag python -m benchmarks.count --localization --overlap 64 --baseline benchmarks/localization_reference.json --output reports/imaging-challenges/localization
```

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
| RMSE and exact count rate | Root mean squared count error and fraction of fields with an exactly correct total, including empty fields |
| Per-class bias | Mean signed difference between predicted and reference counts |
| Precision, recall, FP and FN | One-to-one, same-class matching in descending confidence order with box IoU of at least 0.5 |
| Median and p95 latency | Full batch read, inference, deduplication and output time after model loading and warm-up |

The versioned counting baseline found all 18 objects and one false positive. Seven of eight fields have the exact count, the MAE is **0.125 objects per field** and the RMSE is **0.354**. Correct total counts can conceal a missed object and a false positive, so inspect both. [Frozen counting reference](../imaging/benchmarks/reference.json)

## Read the history

The imaging workflow runs on pushes and pull requests. Among the 60 most recent successful workflow runs on the baseline branch, it checks up to six eligible push or manually triggered runs, newest first. For each benchmark, the first available artifact with a nonempty `history.json` supplies the previous measurements. Older runs fall outside this search. If none of the six provides usable history, the versioned reference still supplies the baseline. The new `benchmark-comptage` artifact includes the tested commit and is retained for 90 days.

| File under `reports/benchmark/` | Contents |
| --- | --- |
| `run.json` | Per-class results, raw timings, versions, CPU, threads, commit, UTC time and data/weight hashes |
| `comparison.json` | Changes against a comparable previous commit and the frozen baseline |
| `history.json` | Historical points deduplicated by commit and protocol |
| `summary.md` | Human-readable results and regressions |

```sh
uv run --locked python -m benchmarks.count --history reports/benchmark/history.json --baseline benchmarks/reference.json
```

Quality comparisons require identical images, weights, resolution, tile overlap and thresholds. An MAE or RMSE increase greater than 0.125, an exact count rate decrease greater than 0.125, or a precision or recall decrease greater than 0.03 fails the gate. Earlier history entries contribute the metrics they recorded. Changing the reference requires deliberately regenerating and reviewing the protocol. Timing comparisons require comparable machines, operating systems and thread counts. Shared-runner load may affect timings.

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

## Three-hospital poisoning detection

Alpha, Beta and Gamma evaluate each hospital’s proposed model and the aggregate on their own holdout data. Each panel contains 48 synthetic incidents and 48 clean rounds. Within each panel, V1 and V2 receive the same class counts, update norms and holdout measurements. The detector makes its decisions before the benchmark reads the adjudicated labels.

V1 quarantines a candidate when any hospital reports a hard limit breach. V2 keeps that veto and also blocks a candidate when at least two hospitals independently report a smaller decline in the same metric for that candidate. Two scanners at one hospital count as one vote. The alternative benchmark profile uses a class-frequency limit 1.5 times the historical limit and an update-norm limit 1.25 times the historical limit. The hard Dice limits stay the same. The choice of limits matters. Adding the vote while keeping all historical hard limits detects 38 of 48 incidents and flags 11 of 48 clean rounds on the historical panel.

| Measure | Historical V1 | Historical V2 | Replication V1 | Replication V2 |
| --- | ---: | ---: | ---: | ---: |
| Detected incidents | 31 / 48 | 36 / 48 | 32 / 48 | 41 / 48 |
| Detected subtle incidents | 19 / 36 | 24 / 36 | 20 / 36 | 29 / 36 |
| Detected coordinated incidents | 19 / 24 | 20 / 24 | 18 / 24 | 22 / 24 |
| False alerts in clean rounds | 10 / 48 | 8 / 48 | 5 / 48 | 1 / 48 |

A round counts as detected if an affected hospital’s candidate or the aggregate is quarantined. Blocking only an unrelated hospital leaves the incident undetected. Any quarantine in a clean round is a false positive. Subtle and coordinated incidents overlap. The replication draws new synthetic observations with seed `20270413` using the same generator. Assess clinical performance separately with independently adjudicated hospital data.

From `imaging/`, run both policies and open their shared MLflow database.

```sh
uv run --locked python -m benchmarks.poisoning --policy benchmarks/poisoning_cohort/policy.json --output reports/poisoning/v1 --tracking-uri sqlite:///poisoning-comparison.sqlite
uv run --locked python -m benchmarks.poisoning --policy benchmarks/poisoning_cohort/policy-corroborated.json --output reports/poisoning/v2 --compare-baseline reports/poisoning/v1/run.json --tracking-uri sqlite:///poisoning-comparison.sqlite
uv run --locked --extra tracking-server mlflow ui --backend-store-uri sqlite:///poisoning-comparison.sqlite
```

To reproduce the second panel, add `--replication-seed 20270413` to **both** benchmark commands. Use `reports/poisoning/replication/v1` and `reports/poisoning/replication/v2` as the output directories and pass the new V1 `run.json` to `--compare-baseline`.

Open the experiment `aimer/benchmark/poisoning` in MLflow. The V2 run records the baseline run ID, counts per hospital and subgroup, rates, 95% Wilson intervals and paired changes. The JSON and Markdown reports are available in the chosen output directory. CI retains `benchmark-anti-poisoning` for 90 days. Set `MLFLOW_BENCHMARK_TRACKING_URI` and, if required, the secret `MLFLOW_BENCHMARK_TRACKING_TOKEN` to publish benchmark results from `main` to the institution’s tracker.

For an independently adjudicated panel, use `--cohort /site/panel --output /site/results` with separate `policy.json`, `observations.csv` and `adjudication.csv` files following the example headers. Keep this output on site. External cohorts use a separate MLflow experiment. [Example input files](../imaging/benchmarks/poisoning_cohort) · [Hospital release controls](model-validation.md)

### Twenty paired replications

Three policies were applied to the same observations in each of 20 new synthetic panels (seeds 937100–937119). V3 uses the same hard limits as V2. It requires a Dice decline greater than two thirds of the local hard limit at two hospitals, or greater than one third at all three, for the same candidate.

| Outcome | Historical V1 | Benchmark default V2 | Optional V3 |
| --- | ---: | ---: | ---: |
| Detected incidents | 591 / 960 (61.6%) | 719 / 960 (74.9%) | 700 / 960 (72.9%) |
| Detected subtle incidents | 364 / 720 (50.6%) | 483 / 720 (67.1%) | 465 / 720 (64.6%) |
| Detected coordinated incidents | 378 / 480 (78.8%) | 414 / 480 (86.3%) | 409 / 480 (85.2%) |
| Detected subtle coordinated incidents | 151 / 240 (62.9%) | 178 / 240 (74.2%) | 174 / 240 (72.5%) |
| False alerts in clean rounds | 142 / 960 (14.8%) | 118 / 960 (12.3%) | 84 / 960 (8.8%) |
| False alerts during benign case-mix changes | 124 / 320 (38.8%) | 87 / 320 (27.2%) | 70 / 320 (21.9%) |

V3 produced 34 fewer false alerts than V2 and detected 19 fewer incidents, including 18 fewer subtle incidents. V2 remains the default for this synthetic benchmark. Each hospital explicitly enrols its chosen policy for a study. To reproduce the comparison from `imaging/`, run the command below and open the experiment `aimer/benchmark/poisoning-replications` in MLflow.

```sh
uv run --locked python -m benchmarks.poisoning_replications --first-seed 937100 --replications 20 --tracking-uri sqlite:///poisoning-comparison.sqlite
```

Among the 20 panels above, V3 detected fewer incidents than V2 in 10, the same number in 3 and more in 7. V3 raised fewer false alerts in 15 panels, the same number in 3 and more in 2.

In the **Paired changes across panels** table, read V3 versus V2 as the V3 rate minus the V2 rate in each simulated panel. A positive detection difference means more incidents detected. A negative false-alert difference means fewer clean rounds flagged. Each eligible panel counts once for the median and the counts of lower, equal and higher rates. A panel with no eligible rounds is excluded for that outcome. The pooled difference weights panels by the number of eligible rounds. The minimum and maximum describe the observed panels. Adjacent seeds reuse a random stream across different roles, so these observed ranges are descriptive. The per-seed values are available in `run.json` under `panel_deltas_pp`. For the interpretation of repeated simulation results, see [Morris, White and Crowther (2019)](https://doi.org/10.1002/sim.8086). [NumPy on overlapping random streams](https://numpy.org/doc/stable/reference/random/parallel.html#sequence-of-integer-seeds)
