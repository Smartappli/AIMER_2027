# Train across hospitals

**English** · [Français](fr/federation.md) · [Nederlands](nl/federation.md) · [Deutsch](de/federation.md)

Hospitals can fine-tune separate copies of the same model, pass one checkpoint from site to site, or average local updates with Flower. In all three modes, each owner authorizes training at their site and the worker reads annotations from its local mount.

The [architecture guide](architecture.md#cross-institution-training-and-release) maps the roles of the portal, the site workers and the three independent model evaluators.

## Start a cross-hospital study

1. Train a segmentation or counting model in the imaging workshop. A completed federated segmentation run can also be the starting model. A counting report contains detections and cannot serve as a checkpoint.
2. Open **Cross-institution studies → Share a trained model**. Choose the starting checkpoint, training mode and poisoning-detection profile. List participating hospitals, research centres, universities or teams by domain, in order. The portal copies the selected weights into a private, read-only checkpoint.
3. At each participating site, the owner signs in on the invited subdomain, opens the study and enters the name of the prepared local dataset and the number of epochs. Follow each site’s progress on the study page. If a stage fails, the owner of the affected site can retry it.

Expand the benchmark comparison to see how V2 and V3 performed on the same 20 synthetic panels. V2 detected 719 of 960 incidents and raised 118 false alarms in 960 clean rounds. V3 detected 700 and raised 84 false alarms. The choice applies to every participant and round. The organizer can change it until the first training job is created. Existing studies retain their enrolled policy unless the organizer selects a profile before training. Each hospital must approve the chosen rules before the starting checkpoint is validated. [Enroll the profiles](model-validation.md#study-poisoning-profiles) · [Benchmark](benchmark.md#three-hospital-poisoning-detection)

| Mode | Starting weights at site B | Starting weights at site C | Who can download the result |
| --- | --- | --- | --- |
| Individual versions | A’s original checkpoint | The same original checkpoint | Each owner downloads their own version and can explicitly share it in a new study. |
| Successive shared model | A’s original checkpoint | B’s completed version | The originator and invited sites can download the final shared checkpoint after the last stage. |
| Flower federated averaging | The seed in round one, then the previous aggregate | The same round's initial weights | The originator and participants download the common model after the requested rounds. |

Open **Contribution history** to see each recorded training or aggregation job, the responsible institution and its current status. In a successive study, steps follow invitation order. In a Flower study, each round lists local training followed by aggregation when that job has been created. This distinction follows the local updates and iterative averaging described by McMahan et al. A retry updates the same row. The owner of a job can open its validation card once a report is available for a completed or quarantined model. [McMahan et al., AISTATS 2017](https://proceedings.mlr.press/v54/mcmahan17a.html)

The portal also supports checkpoint averaging for local demonstrations. With this mode the organizing worker can read individual updates. For confidential averaging across institutions, select **Federated training** and enroll three independent evaluators. [Encrypted averaging](secure-aggregation.md)

The organizer can edit the model, mode, participants and order before training begins. Invitees can decline a pending invitation. Cancelling a study revokes queued and running jobs and prevents new training. The study page refreshes progress for each site. Staff with permission can search studies, inspect participants and cancel selected studies in the central Django administration.

A hospital worker can process uploads submitted by its departments. A team that trains on a mounted dataset needs its own worker, token and mount. Only model tensors are exchanged in these studies. The signed input URL grants the assigned worker access to the selected checkpoint. The source hospital’s images, annotations, case manifest and private job download remain restricted.

## Prepare a dataset at each participating site

### Reserve a training device

The owner selects **Automatic**, **CPU**, **GPU** or **NPU** in the imaging workshop or when enrolling a site. Each hospital can make its own choice for the same study. Later Flower rounds retain the site's choice. Open **Compute capacity** in the imaging workshop to see the local queue, running jobs and the devices reported by authorized workers. A department can also see its parent institution's shared capacity for uploads.

Automatic selection prefers a free training accelerator with the most reported free memory. A CPU-only node yields automatic training to an idle accelerated node at the same site. A host whose accelerators are busy keeps automatic training queued. Explicit GPU or NPU requests wait until that class of training device is available. The scheduler takes the oldest eligible job. An unsatisfied request leaves compatible jobs behind it eligible. Counting reports and checkpoint aggregation have a separate CPU slot.

The worker discovers CUDA and ROCm GPUs, Intel XPU GPUs, Apple Metal GPUs and Ascend NPUs through their PyTorch runtimes. Intel OpenVINO NPUs are listed for inference. On Windows and Linux, a device visible only through its driver has a separate status in the inventory. The worker starts one isolated process per training slot, up to the process CPU count and `WORKER_MAX_JOBS` (default 8). `WORKER_MIN_FREE_MIB` defaults to 512 and applies where the backend reports free memory. Actual model, batch and input dimensions determine the memory required. [PyTorch CUDA](https://docs.pytorch.org/docs/stable/cuda.html) · [Intel XPU](https://docs.pytorch.org/docs/stable/notes/xpu.html) · [Apple Metal](https://docs.pytorch.org/docs/stable/notes/mps.html) · [Ascend PyTorch](https://github.com/Ascend/pytorch) · [OpenVINO NPU](https://docs.openvino.ai/2026/openvino-workflow/running-inference/inference-devices-and-modes/npu-device.html)

The default Linux and Windows environments use the locked CPU wheels. To enable acceleration for one Docker worker, install the matching host driver, expose only that hospital's devices, and build the worker with its PyTorch distribution. For example, set `ALPHA_TORCH_ACCELERATOR=cu134` for NVIDIA CUDA or `xpu` for Intel and rebuild `alpha-worker`. The image installs the accelerator variants of the project's pinned PyTorch and torchvision releases from the official wheel index. On native installations apply the matching wheel pair in the worker environment. An Ascend installation also requires a compatible CANN runtime and PyTorch extension. [PyTorch wheel index](https://download.pytorch.org/whl/)

An example Compose override for an NVIDIA host assigns GPU 0 to Alpha.

```yaml
services:
  alpha-worker:
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              device_ids: ["0"]
              capabilities: [gpu]
```

For Intel on Linux, pass the site's render node through Compose `devices`, for example `/dev/dri/renderD128:/dev/dri/renderD128`, with permission to open it. Use a distinct `WORKER_NODE_ID` for each physical node in a site's pool. Worker processes sharing a device namespace use the same node ID. Assign disjoint physical devices to separate hospitals and keep the visible device order stable across replicas. After starting a worker, check the device's training status in **Compute capacity**. [Compose GPU reservations](https://docs.docker.com/compose/how-tos/gpu-support/) · [Resource metrics](observabilite.md#worker-resources-and-network-traffic)

To check an accelerated installation with a synthetic image, set `AIMER_TEST_TRAIN_DEVICE` to an identifier shown by the worker, such as `xpu:0`. From `imaging/`, run `python -m unittest discover -s tests -p test_worker.py` in that environment. The segmentation test trains a timm/SMP model and opens its saved checkpoint.

On the Windows verification host, PyTorch 2.15.0+xpu trained an SMP U-Net with a timm ResNet-18 encoder for one epoch on two synthetic 128 × 128 images. The Intel Arc 140T reported a peak allocation of 277.84 MiB. OpenVINO 2026.5 also discovered the Intel AI Boost NPU and executed a separate synthetic inference check. The workshop presents that NPU as inference-only.

### Mount the local training data

Mount a private dataset root and set `SITE_DATASETS_DIR` on that worker. Compose uses `/site/datasets`. An owner who enters `histology` selects `/site/datasets/histology/`. Each hospital can use a different local name.

For timm/SMP segmentation, put this `manifest.json` in the selected directory. Use paths relative to that directory.

```json
{"cases": [{"image": "images/field-01.png", "mask": "masks/field-01.png"}]}
```

For Ultralytics detection or instance segmentation, provide `data.yaml`, an image directory and the corresponding YOLO text labels. Use bounding boxes for detection and polygons for instance segmentation. The training split and class order must match the site’s trusted detector architecture in `COUNT_WEIGHTS`. Sites exchange safetensors checkpoints. Construct the model from the local trusted template.

```yaml
train: images/train
names: [cell, marker]
```

Place the images in `images/train/` and their labels in `labels/train/`. In the workshop, **Train counting model** produces a shareable checkpoint from this dataset. `COUNT_TRAIN_SIZE` sets the local training resolution and defaults to 640 pixels.

## Standalone Flower gRPC deployment

Each hospital trains an SMP U-Net with a timm ResNet-18 encoder on its own images. In an encrypted study, authorized evaluators examine the three proposed models. The coordinator receives encrypted contributions and the information needed to combine them. All three hospitals must approve the result. Each worker saves the same released checkpoint.

Prepare a private `manifest.json` in `FEDERATION_DATA_DIR` at each site. Compose mounts `sites/alpha/federation/`, `sites/beta/federation/` and `sites/gamma/federation/` on their respective workers. Include the shared study identifier.

```json
{
  "study": "segmentation-pilot",
  "cases": [{"image": "images/slice-001.png", "mask": "masks/slice-001.png"}]
}
```

Start the coordinator for this study.

```sh
docker compose --profile federation up -d flower
```

Each owner opens **Federated training**, selects `resnet18 / unet`, enters the number of local epochs and leaves uploads empty. The coordinator requires exactly three hospitals. Set `FLOWER_ROUNDS` to the number of rounds agreed in the trusted study roster. Each new round starts from the approved shared model.

Hospital deployments require TLS and a trusted roster. For an isolated demonstration with synthetic data, an operator can explicitly enable clear contributions with `FLOWER_DEMO_INSECURE=1`. Configure `FLOWER_CA` on workers and `FLOWER_CA`, `FLOWER_CERT`, `FLOWER_KEY` on the coordinator. `FLOWER_ADDRESS` is the worker destination and `FLOWER_LISTEN` the coordinator bind address. [Three-hospital encrypted aggregation and key custody](secure-aggregation.md).

The transport test runs a real gRPC coordinator and three hospital processes on loopback. It verifies that Alpha, Beta and Gamma each finish local training and receive identical aggregate weights. From `imaging/`, run `uv run --locked python -m unittest discover -s tests -p test_federation_transport.py`.
