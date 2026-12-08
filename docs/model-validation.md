# Research model release and practical exercises

Open **Practice workshop** from the authenticated institution header. Any institution member can change a synthetic detector threshold, count missed objects, judge a model on Alpha, Beta and Gamma, and compare longitudinal counting error. The exercises use session progress and create no training jobs. The language selector covers English, French, Dutch and German.

**Validation history** in the imaging workshop shows a model owner's reviews, quarantine reasons and JSON-LD cards. A change in model profile, hospital, device or policy digest starts a different comparison series. The counting benchmark separately measures a pinned synthetic dataset, checkpoint and protocol in CI, with stored historical metrics and execution times. [Counting benchmark](benchmark.md)

## Four release controls

| Control | Evidence and consequence |
| --- | --- |
| Training provenance | Match the observed image/annotation fingerprint, true sample count and class histogram against the local steward's reviewed manifest. Check two distinct reviewer identities and detect shifts against the previous histogram. A drift waiver is bound to the exact approved fingerprint. |
| Update integrity and influence | Require compatible finite tensors, compare the relative L2 update with a trusted baseline and cap each institution's effective average weight at one half. Native Flower updates are bound to an enrolled hospital and a unique round challenge. |
| Independent performance | Each hospital evaluates the frozen candidate and its reference on a separately enrolled holdout. Check for overlap with local training patients or image hashes. Measure Dice for segmentation or matched recall and count MAE for detection, split by device. |
| Aggregate reconstruction and attribution | Reconstruct the aggregate from approved contributions and sample counts. Compare tensor values, retained buffers and model metadata. On a suspect three-hospital aggregate, evaluate alternatives with each contribution omitted. Missing diagnostics do not release the checkpoint. |

Each evaluator accepts review requests using its own credential. Training workers cannot promote their own uploads. The release service freezes the attempt, gathers all three reports and reports the decision to the portal. A pending or quarantined model cannot advance a study or be downloaded as a released artifact. Each quarantine is persisted in the local SQLite journal before publication and replayed to the MLflow experiment `aimer/model-quality`. Run the Compose tracking profile or set MLFLOW_TRACKING_URI to an authorized server. Keep the quality-audit volume and monitor the pending queue. A service outage leaves the release pending until the lease can be claimed again.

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

Use the same canonical training inventory implementation as the trainer in `workshop_ml.quality_data`. Review the actual population, labels and data rights independently. Digests bind the reviewed inventory to the bytes seen by training. The smoke fixtures illustrate a complete synthetic enrollment for both model types. Holdouts, identities and raw images remain at the evaluating institution.

Approve the SHA-256 of every trusted Ultralytics template before loading it. Supply the verified digest in COUNT_WEIGHTS_SHA256 or a read-only file named `count.pt.sha256` next to `count.pt`. The loader checks a private copy before passing it to Ultralytics. Only the institution's model custodian may change the approved digest. Federated participants exchange safetensors.

## Explain a case locally

In the imaging environment, run `python -m workshop_ml.explain reviewed.safetensors image.png annotation.png private-output --patch 0`. Use a reviewed binary segmentation model and aligned image and mask. The command writes a foreground probability map, a signed occlusion-sensitivity map and JSON with input-window coordinates, checkpoint digest and measured values. It measures the change in mean foreground probability inside the annotated region when each grid cell is replaced by the per-channel mean. Red denotes a probability decrease and blue an increase. Values depend on the ROI, perturbation and preprocessing. Investigate acquisition artifacts and validate with domain experts. A heatmap does not establish a causal or diagnostic relationship.

For detection, the private counting JSON records each instance's class, confidence and bounding box in source-plane pixels. Inspect the annotated field alongside the proposed detections and review false positive and missed objects. Keep case-level images, maps and exported reports inside the institution's approved environment.

For whole-image classification, the synthetic timm benchmark accepts `--explain-case N` for a held-out field numbered 0–17. It records the original predicted class, probability, reference class and evaluation fingerprint. Each occlusion cell measures the change in probability for that same original class, even if a different class becomes the new prediction. Read the signed map together with the original field and numeric values. This explanation currently applies to the benchmark classifier. [Reproduce the two runs](benchmark.md#compare-training-augmentation-and-explain-a-prediction)
