# Research model release and practical exercises

**English** · [Français](fr/model-validation.md) · [Nederlands](nl/model-validation.md) · [Deutsch](de/model-validation.md)

Sign in and open **Practice workshop** from the institution header. Any member can adjust a detector threshold, count missed objects, compare a model’s results at Alpha, Beta and Gamma, and track counting errors over time. Progress is saved in the session. These exercises use synthetic data and do not start a training job. Choose English, French, Dutch or German in the language selector.

In the first exercise, select 50% and update the detections. Look at which symbols have a frame. Open **Compare precision and recall**, then try 60%. Which detection disappears? The first fraction counts correct detections among all detections. The second counts detected objects among all annotated objects.

In the next two exercises, make your choice, then check the calculation. Compare each hospital’s change with the equally weighted mean. Does one site cross the limit? For the counting runs, check the protocol first, then divide the total absolute error by the image count. A result from a different protocol cannot establish improvement over A in this exercise.

**Validation history** in the imaging workshop shows a model owner's reviews, quarantine reasons and JSON-LD cards. A change in model profile, hospital, device or policy digest starts a different comparison series. The counting benchmark separately measures a pinned synthetic dataset, checkpoint and protocol in CI, with stored historical metrics and execution times. [Counting benchmark](benchmark.md)

Each measurement links to its run’s JSON-LD card. **Candidate minus reference** compares two measurements in the same review. **Candidate minus previous candidate** links to the preceding run with a candidate value in the same series. Runs are ordered by job creation time, then by job identifier if timestamps match. A missing measurement is shown as unavailable. A missing or invalid policy digest excludes a measurement from historical comparisons. Differences retain their sign and use the metric’s original units. For example, a Dice increase from 0.80 to 0.85 is 0.05.

The JSON-LD card reports the settings stored for the job. For local or federated segmentation this includes the encoder, decoder and configured number of local epochs. For detector training it reports the configured epochs. An aggregation is labelled separately and an instance-counting run is identified as inference. Neither operation trains locally. When MLflow tracking is enabled, its `operation` and training parameters follow the same distinction. The epoch setting records the requested count. Checking how many epochs completed requires execution evidence. CLAIM item 25 asks researchers to describe their training procedure and hyperparameters. [CLAIM 2024, item 25](https://rsna.github.io/claim/item-25.html)

For each candidate, validation history lists the hospitals that reported a warning on the independent holdout, the metric, and the number of votes needed for that rule. A hospital counts once per metric and rule, even if several devices cross the threshold. For example, two votes on a three-hospital rule remain below quorum. A separate reason reported by one hospital can still block release. The JSON-LD card preserves each site's reason codes and includes `holdout_warnings` when the report supplies it. Older reports without this field cannot establish how each site voted. The history uses the same counting function as the release decision so the owner can check the evidence against the rule. NIST AI RMF Playbook MEASURE 2.8 recommends documenting transparency and accountability risks. The voting thresholds come from the project’s release policy. [NIST AI RMF Playbook, MEASURE 2.8](https://airc.nist.gov/airmf-resources/playbook/measure/)

In **Validation history**, the institution owner can select **Acknowledge quarantine** after reading the site reports. The portal records who first acknowledged the case and when. The model stays blocked. Check the recorded reasons and dataset version with the affected sites before submitting a corrected candidate for independent review. This trace implements one aspect of the NIST guidance on recording investigation actions. [NIST SP 800-61 Rev. 3, RS.AN-06](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r3.pdf)

Each card in validation history shows when the job was created and when the portal first recorded its review decision. In JSON-LD the top-level `dateCreated` records job creation. The review document in `subjectOf` has its own `dateCreated` because Schema.org defines this property for the creation of a work. A repeated submission preserves the original time. For older reports the portal displays “Not available” and omits the document’s date. Each time is shown with its time zone. [Schema.org, dateCreated](https://schema.org/dateCreated) · [Schema.org, DigitalDocument](https://schema.org/DigitalDocument)

## Four release controls

| Control | Evidence and consequence |
| --- | --- |
| Training provenance | Match the observed image/annotation fingerprint, true sample count and class histogram against the local steward's reviewed manifest. Check two distinct reviewer identities and detect shifts against the previous histogram. A drift waiver is bound to the exact approved fingerprint. |
| Update integrity and influence | Require compatible finite tensors, compare the relative L2 update with a trusted baseline and cap each institution's effective average weight at one half. Native Flower updates are bound to an enrolled hospital and a unique round challenge. |
| Independent performance | Each hospital evaluates the frozen candidate and its reference on a separately enrolled holdout. Check for overlap with local training patients or image hashes. Measure Dice for segmentation or matched recall and count MAE for detection, split by device. |
| Aggregate reconstruction and attribution | Reconstruct the aggregate from approved contributions and sample counts. Compare tensor values, retained buffers and model metadata. On a suspect three-hospital aggregate, evaluate alternatives with each contribution omitted. Missing diagnostics do not release the checkpoint. |

Each evaluator uses its own credential. Training workers cannot promote their own uploads. The release service freezes the attempt, gathers reports from all three sites and sends its decision to the portal. Only a released model can advance the study or be downloaded as a released artifact.

The service records each quarantine in a local SQLite journal before sending it to the `aimer/model-quality` experiment. Keep the quality-audit volume, run the Compose tracking profile or set `MLFLOW_TRACKING_URI` to an authorized server, and monitor the pending queue. If service is interrupted, the release stays pending until the lease can be claimed again.

## Poisoning detection tests

Alpha, Beta and Gamma each return a pass, a veto, or no report. The portal integration test submits all 27 combinations through the release API. One combination releases the checkpoint. Seven complete combinations place it in quarantine. The 19 combinations with a missing report leave the release pending. A decision labelled approved must agree with the site reports. [Release API tests](../website/test_release.py)

| What the tests vary | What they verify |
| --- | --- |
| Training annotations and provenance | A revised mask with identical class counts requires a new review at each hospital. The tests exercise repeated reviewers, the class-drift threshold and a waiver bound to a particular inventory. |
| Submitted tensors and contribution weights | Invalid tensors, sample counts, site identities and round signatures block promotion. Two-site and three-site examples verify the effective cap on a hospital's weight against the actual averaged tensor. |
| Independent holdouts | A shared image or patient, a changed reference mask and an empty holdout raise distinct review failures. Segmentation runs exercise the exact Dice and update thresholds. A real Ultralytics detector and an untrained control exercise recall and count MAE on synthetic fields. |
| Aggregate reconstruction | A changed frozen integer buffer is detected even with identical trainable weights. Duplicate or missing contributors and unverified counts are covered. When a leave-one-hospital-out diagnostic fails, the original quarantine still applies. |
| Failures and recovery | An unavailable evaluator, incomplete device scores, a changed policy or unusable numeric evidence leave delivery pending. Flower preserves the last approved in-memory and on-disk model. The alert journal tests cover MLflow outages, retry and deduplication. |
| Distribution in each study mode | Individual training isolates the refused version, successive training stops at the refused predecessor, and federated averaging blocks download and the next round at all three hospitals. |

Run the imaging scenarios from `imaging/` with `uv run --locked python -m unittest discover -s tests -p test_poisoning_detection.py`. From the repository root, `uv run --locked python manage.py test website.test_release website.test_studies` runs the portal cases against PostgreSQL. The fixtures use synthetic images and enrolled research thresholds. A site-specific validation study is needed to estimate sensitivity and false-positive rates on hospital data. [Imaging scenarios](../imaging/tests/test_poisoning_detection.py) · [Native round and MLflow tests](../imaging/tests/test_model_review.py) · [Study-mode tests](../website/test_studies.py)

## Enroll a policy

Mount each site's private review directory separately from training data. For example, a counter study uses `review/alpha/v1/count/policy.json`, with corresponding folders for Beta and Gamma. Segmentation profiles use `<decoder>-<encoder>`. Include a read-only local trusted detector template as `count.pt` at each review mount and on the central reference mount for counter aggregation. For native Flower, enroll `review/reference/segmentation.safetensors` as the trusted initial model. Provision unique tokens from the environment example. Use TLS and distinct operator identities for separate institutions.

The policy has these required fields. Provision it before submitting a training job and keep the policy and holdouts outside the trainer's write permissions.

| Field | Contents |
| --- | --- |
| baseline, baseline_sha256 | Relative reference checkpoint path and SHA-256 verified by the local research steward. |
| datasets | Mapping keyed by the enrolled local dataset slug, or `uploads` or `federation` for their corresponding tasks. Each entry contains version, fingerprint, samples, class_counts, previous_class_counts, reviewers, patients and image_hashes. An explicitly accepted class shift can include reviewed_drift equal to the approved fingerprint. |
| holdout | Records with pseudonymous patient and device aliases, image and image_sha256. Segmentation adds mask and mask_sha256. Detection adds planes with per-plane arrays of class index and pixel-space boxes [class,x0,y0,x1,y1]. |
| limits | Nonnegative bounds for class_shift, relative_update and the permitted performance changes (dice for segmentation, recall and mae for counting). The study team must validate these values and establish adequate holdout sizes. |
| count_options | Optional fixed counting parameters, including confidence, tile, overlap_px and iou. Record these with the approved protocol. |
| `corroboration` | Optional lower threshold for a change in a holdout metric. For example, with `limits.dice` set to 0.055, `{"dice": 0.0275}` gives a warning when the Dice score drops by more than 0.0275. |

Enroll each image file once per site holdout. The evaluator checks the file against its enrolled SHA-256, then checks that digest across all devices in the holdout before scoring either model. A repeated file places the candidate in quarantine with the reason `duplicate_holdout_image`. The report omits the file name, patient alias and image digest. Distinct images of one patient, the planes of one volume and reuse of the holdout for later model comparisons remain valid. The check covers byte-identical copies. Duplicates can give certain observations extra weight in an evaluation set, as Gröger and colleagues describe. [Gröger et al., NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/hash/a7ce9b6a4db012cdaac28dd48989a17d-Abstract-Datasets_and_Benchmarks_Track.html)

A candidate goes into quarantine when two different hospitals flag the same metric on that candidate. Several scanners at one hospital count as one vote. One hospital exceeding its hard limit still blocks release. Enroll the thresholds in each site’s signed-off study policy before training. The synthetic benchmark also raises its class-frequency and update-norm limits. A change that crosses only an old limit may therefore escape review. Check these limits on independently reviewed local cases.

For a study with three independent reviewers, the concordance profile accepts two warning levels for the same metric. With a hard Dice limit of 0.06, `{"dice": {"two_sites": 0.04, "three_sites": 0.02}}` blocks a candidate when two hospitals each lose more than 0.04 or all three lose more than 0.02. A loss above 0.06 at one hospital still blocks release.

Use the same canonical training inventory implementation as the trainer in `workshop_ml.quality_data`. Review the actual population, labels and data rights independently. Digests bind the reviewed inventory to the bytes seen by training. The smoke fixtures illustrate a complete synthetic enrollment for both model types. Holdouts, identities and raw images remain at the evaluating institution.

Approve the SHA-256 of every trusted Ultralytics template before loading it. Supply the verified digest in COUNT_WEIGHTS_SHA256 or a read-only file named `count.pt.sha256` next to `count.pt`. The loader checks a private copy before passing it to Ultralytics. Only the institution's model custodian may change the approved digest. Federated participants exchange safetensors.

### Verify a checkpoint before reuse

The portal attaches the SHA-256 from the earlier approval to the parent checkpoint and to each contribution in a study round. The training worker and the independent release worker hash each downloaded file as they receive it. They require a nonempty file matching its recorded digest before training, aggregation or evaluation can use it. A mismatch fails the training job or leaves the independent review pending. A transport failure also prevents use and retains its own error type in the service log.

When an older approval lacks a usable digest, select a checkpoint with an existing verifiable approval or have the model reviewed again. Deploy the portal and both workers together so the assignment and its readers support this check. Comparing the bytes with the digest binds reuse to a particular approved artifact and relies on the integrity of the stored approval. SLSA describes this comparison as one step in verifying provenance and separately specifies signature and trust checks. [SLSA v1.2, Verifying artifacts, step 1](https://slsa.dev/spec/v1.2/verifying-artifacts)

<a id="study-poisoning-profiles"></a>

### Enroll the profiles offered by a study

Before the starting checkpoint is approved, each hospital’s research steward records the profiles it supports in its own `policy.json`. The SHA-256 recorded with the starting checkpoint pins that file throughout the study, including subsequent rounds and aggregates. To add a profile to a previously approved policy, enroll a new policy version and qualify a starting checkpoint under it.

This excerpt adds both choices to a synthetic segmentation policy with `limits.dice` set to 0.06. Select thresholds using independent local validation data. Each site keeps its own hard limits.

```json
{
  "poisoning_profiles": {
    "v2": {"dice": 0.03},
    "v3": {"dice": {"two_sites": 0.04, "three_sites": 0.02}}
  }
}
```

For counting, configure both `recall` and `mae` in each profile. V2 uses one threshold per metric. V3 uses `two_sites` and `three_sites` per metric. All warning thresholds must be positive and below the corresponding hard limit. The three-site threshold must be lower than the two-site threshold.

Studies created before profile selection keep their original policy. A site with an older `corroboration` field can attest a selected profile when its rules fully match that profile and the model’s metrics. If `poisoning_profiles` is present, the selection must appear there. An absent profile, an incompatible configuration or a changed policy digest blocks release.

## Investigate a change in category labels

The three-hospital benchmark reports false positives on benign case-mix changes and sensitivity to category frequency and coding incidents. A prevalence change can be genuine. If reviewers confirm a coding error against an independently approved label mapping, correct the source in a new dataset version, retrain from the last approved checkpoint and repeat the three-site review. Unresolved label ambiguity stays in quarantine. [Measurement protocol and baseline](benchmark.md#three-hospital-poisoning-detection)

## Explain a case locally

In the imaging environment, run `python -m workshop_ml.explain reviewed.safetensors image.png annotation.png private-output --patch 0`. Use a reviewed binary segmentation model and aligned image and mask. The command writes a foreground probability map, a signed occlusion-sensitivity map and JSON with input-window coordinates, checkpoint digest and measured values. By default it measures the change in mean foreground probability inside the annotated region when each grid cell is replaced by the per-channel mean. Red denotes a probability decrease and blue an increase. Values depend on the ROI, perturbation and preprocessing. Investigate acquisition artifacts and validate with domain experts. A heatmap does not establish a causal or diagnostic relationship.

The defaults are `--grid 4 --baseline mean`. To compare replacements, repeat the command in another output directory with `--baseline zero`, keeping the grid and annotation fixed. A grid with N cells per axis requires one original prediction and N² perturbed predictions. In `explanation.json`, `fill_values` records the replacement in each model input channel. Each rectangle includes the left and top edges and excludes the right and bottom edges.

For detection, the private counting JSON records each instance's class, confidence and bounding box in source-plane pixels. Inspect the annotated field alongside the proposed detections and review false positive and missed objects. Keep case-level images, maps and exported reports inside the institution's approved environment.

For whole-image classification, the synthetic timm benchmark accepts `--explain-case N` for a held-out field numbered 0–17. It records the original predicted class, probability, reference class and evaluation fingerprint. Each occlusion cell measures the change in probability for that same original class, even if a different class becomes the new prediction. Read the signed map together with the original field and numeric values. This explanation currently applies to the benchmark classifier. [Reproduce the two runs](benchmark.md#compare-training-augmentation-and-explain-a-prediction)

The local file `roi.png` shows the resized mask used for scoring, with included pixels in white. `roi.foreground_pixels` gives its area in pixels. `source_window` locates the tile on the source plane. Map rectangles use model input pixels. For classification use `--explain-grid` and `--explain-baseline`. When comparing replacements, check that `input_tensor.sha256`, `model_state_sha256` and the `target` class match. `evaluation_contrast` describes the field transformation. For segmentation also match the checkpoint and mask fingerprints.

[Three-hospital encrypted aggregation and key custody](secure-aggregation.md).

## Compare two sets of binary masks locally

From `imaging/`, prepare `pairs.json` with one row per held-out image or volume. Use a consistent local pseudonym, one annotation and two predictions on the same grid, encoded as 0/1 or 0/255. The example shows the file layout. Replace these names with local files.

```json
{"cases":[{"patient":"P1","image":"a.png","mask":"label.png","baseline":"first.png","candidate":"second.png"}]}
```

```sh
uv run --locked python -m workshop_ml.paired_masks pairs.json > comparison.json
```

Report version 2 retains the earlier scores. On positive references, `positive_case_transitions.counts` counts cases by baseline row and candidate column. `empty` means no predicted foreground, `disjoint` means foreground entirely outside the reference and `overlap` means at least one shared pixel. `no_overlap_fraction_on_positive_cases` combines the first two states, averages within each patient and then across patients. Lower is better for this measure. One overlapping pixel does not establish that the mask is adequate. [Worked example (French)](plans/decisions-atelier.fr.md)

Each patient contributes equally within each group. A positive change in Dice on annotated targets favours the candidate. A positive change in the fraction of empty-reference cases with any predicted foreground favours the baseline. An unavailable estimate is `null`. The exploratory paired bootstrap interval can be unreliable in small samples. Keep the report on site. This analysis does not affect release decisions. [Method and limitations (French)](plans/validation-scientifique.fr.md)
