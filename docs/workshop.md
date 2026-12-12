# Imaging workshop guide

**English** · [Français](fr/workshop.md) · [Nederlands](nl/workshop.md) · [Deutsch](de/workshop.md)

## Institutions, departments and teams

As the central administrator, open the public administration site. Create an active account in **Accounts**, then open **Website → Institutions → Add**. Choose **Hospital**, **Research center** or **University** and enter its name, subdomain and owner. A slug such as `north-hospital` creates the host `north-hospital.localhost` and schema `north_hospital`. Use the schema name for the worker token. The central administrator can change the institution type later. Its teams inherit that change and keep their domains, members and studies. Existing institutions start as hospitals.

Sign in on the subdomain of the institution you want to use. As its owner, you can add existing accounts, send or resend invitations, cancel them and remove members. As a member, you can browse the scientific catalogue. Only the current workspace owner can submit jobs, view their progress, download results and manage studies. If you belong to several institutions, each has its own permissions and session.

1. Sign in as the owner of `alpha.localhost:8000`. Add the future team owner to the institution if needed.
2. Select **Create a team** in the dashboard’s clinical departments, laboratories or faculties section. A slug of `radiology` produces `radiology.alpha.localhost:8000`. Another institution can use the same slug.
3. Sign in on the team domain to manage its members and imaging jobs. The institution owner can rename the team or transfer ownership. Existing jobs stay in the workspace that submitted them.

## Prepare images and annotations

| Format | Processing unit | Binary segmentation label |
| --- | --- | --- |
| PNG, flat TIFF | 2D image | Aligned binary mask |
| DICOM `.dcm` | Single grayscale or RGB frame | Mask with the same pixel dimensions |
| NIfTI `.nii` or `.nii.gz` | Native-grid slice along the z axis | Volume with matching shape and affine |
| OpenSlide-compatible SVS or pyramidal TIFF | Level-zero tile | Mask aligned with the slide grid |

Match each image to its mask by filename stem, for example `scan.dcm` and `scan.png`. Positive mask values mark the foreground. An upload accepts up to 64 cases.

For DICOM, the decoder applies modality rescaling and honours MONOCHROME1. Convert multiframe files and unsupported compressed encodings before uploading. The decoder scales intensities outside the 8-bit range separately for each field. If your study depends on a specific physical window, apply its windowing protocol first.

## Train a segmentation model

Choose a task in the workshop before entering its settings. Each task link opens its own form and works with a keyboard and with JavaScript disabled. Segmentation asks for paired files, instance counting accepts images or an enabled Orthanc source, local detector training asks for the enrolled dataset name, and federated training uses the study’s local data. After a rejected submission, check the message above the fields, keep or correct the displayed settings, and reselect any files you need. The forms place input instructions next to the relevant controls and give corrective feedback following the W3C WAI guidance. [Form instructions](https://www.w3.org/WAI/tutorials/forms/instructions/) · [User notifications](https://www.w3.org/WAI/tutorials/forms/notifications/)

In **Imaging workshop**, select segmentation training, images, masks, encoder, decoder and epoch count. Albumentations applies the same spatial transform to image and mask and normalizes the image. SMP builds the network with a timm encoder. Training uses AdamW and binary cross-entropy with logits. Download the trained state dictionary in safetensors format. The form offers the tested training architectures. The scientific catalogue covers additional candidates. [timm encoders](https://huggingface.co/docs/timm/main/reference/models) · [SMP models](https://smp.readthedocs.io/en/latest/models.html) · [Joint transformations](https://albumentations.ai/docs/3-basic-usage/semantic-segmentation/)

## Train and use an instance counter

A site operator supplies a trusted local `count.pt` detector or instance segmenter. Record the classes, confidence threshold, tile settings and evaluation protocol. You can train a local starting detector with Ultralytics.

```sh
uv run --locked yolo detect train model=yolo11n.yaml data=/site/annotations/data.yaml pretrained=False
```

For instance masks, use `yolo segment train model=yolo11n-seg.yaml` and polygon annotations. Mount the selected checkpoint in the correct hospital. To fine-tune it through the portal, choose **Train counting model** and the name of its annotated local dataset. Completed segmentation and counting models can be shared through a [cross-hospital study](federation.md).

For inference, choose **Instance counting** and upload images. The worker tiles large images, maps predictions into the original coordinate system and removes duplicates in overlapping tiles. The JSON result records the checkpoint hash, thresholds, per-image and per-plane counts, class, confidence and coordinates. Review false positives and missed objects using independent annotations. [Counting benchmark](benchmark.md)

## Follow a job

The workshop queue and study participant list show a message when updates are interrupted. The last data received stay visible. A second message confirms the next successful update. A focused result link keeps keyboard focus while the result is still listed.

If an update takes more than 30 seconds, the browser stops waiting, keeps the last data received and retries on the next cycle. Pausing manually suspends these attempts.

Choose **Pause automatic updates** to keep the current view while jobs continue on the server. **Resume automatic updates** retrieves the current state immediately. With JavaScript disabled, reload the page to see new data.

Open **Job archive** to find earlier jobs, including those outside the 50 most recent. Filter by task and status or enter the full job UUID. Each row gives the submission time. Completed jobs link to their output. For a completed or quarantined job with a review, choose **Read validation report** to jump to its decision and recorded reasons in the portal. **Validation card (JSON-LD)** opens the structured data for the same job. The link labels distinguish the two destinations in the context of the job row. [WCAG 2.2, link purpose in context](https://www.w3.org/WAI/WCAG22/Understanding/link-purpose-in-context.html)

The owner can follow progress and download a completed result from the workshop on the same subdomain. A worker renews its lease during calculation. After an expired lease the job can be claimed again with a fresh attempt and output key. In a cross-hospital study, each owner can also see the participating sites and their progress.

The progress display includes elapsed time, CPU, peak RAM, scratch storage and measured network transfers when the worker reports them. Open **Workspace activity** on the dashboard for the paginated, owner-only history of user actions in this workspace. It includes successful sign-ins, sign-outs and permission denials for identified users. [Measurement definitions and journal scope](observabilite.md#worker-resources-and-network-traffic)

## Search the scientific catalogue

In the scientific adviser, each member can choose a medical avatar for their own workspace, listen to the answer or continue in text. [Choose a guide and use voice playback](scientific-avatars.md)

Select the task, image format and optional architecture. A hybrid PostgreSQL and Qdrant catalogue connects installed timm/SMP entries with official model cards, documentation and archived publications. Links identify architecture papers, weight cards, model families, module bibliographies and related methods. CSATv2 has a contextual reference to frequency methods. The verified original MA-Net paper is published by IEEE. [CSATv2](https://huggingface.co/docs/timm/main/models/csatv2) · [MA-Net](https://ieeexplore.ieee.org/document/9201310)

For a first search, choose **Segmentation**, leave the architecture empty and enter `polyp segmentation` in **Public research keywords**. Open a study card and follow a passage to its cited PDF page. When live discovery is enabled, the arXiv and PubMed sections show what each service found for the approved keywords. A matching catalogue citation names the provider that also found it. When configured, a private Ollama server can rank candidates using citation IDs verified by the service. Evaluate shortlisted models on separate patients and, where possible, on another hospital’s data. [Search status and Athena import](knowledge.md#verify-a-running-search) · [Corpus and tracing](observabilite.md) · [Metrics Reloaded](https://doi.org/10.1038/s41592-023-02151-z)

Refresh the public references from `imaging/`.

```sh
uv run --locked python tools/refresh_cards.py
uv run --locked --extra rag python tools/refresh_literature.py
uv run --locked --extra rag python -m workshop_ml.catalog
```

[Annotate a sample and segment a region](image-annotation.md).
