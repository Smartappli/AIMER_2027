# Train across hospitals

The workshop offers independent fine-tuning, successive training and Flower federated averaging. Each owner authorizes local training. The site worker reads annotations from its own mounted directory.

The [architecture guide](architecture.md#cross-institution-training-and-release) maps the roles of the portal, the site workers and the three independent model evaluators.

## Start a cross-hospital study

1. Train a segmentation or counting model in the imaging workshop. A completed federated segmentation run can also be the starting model. A counting report contains detections and cannot serve as a checkpoint.
2. Open **Cross-institution studies → Share a trained model**. Select the completed run and a study mode. Enter the participating hospital, research center, university or team domains in order. The portal copies the selected attempt’s weights into a private, read-only checkpoint for the study.
3. Each participant signs in on the invited subdomain and opens the study. Its owner enters the name of a prepared local dataset and the number of epochs. The study page shows each site’s progress. A failed stage can be retried by that site's owner.

| Mode | Starting weights at site B | Starting weights at site C | Who can download the result |
| --- | --- | --- | --- |
| Individual versions | A’s original checkpoint | The same original checkpoint | Each owner downloads their own version and can explicitly share it in a new study. |
| Successive shared model | A’s original checkpoint | B’s completed version | The originator and invited sites can download the final shared checkpoint after the last stage. |
| Flower federated averaging | The seed in round one, then the previous aggregate | The same round's initial weights | The originator and participants download the common model after the requested rounds. |

For managed Flower averaging, invite at least two sites, including the originator if it will train. The originator’s worker aggregates only after every site has finished the round. Flower weights each update by its local training-example count. The coordinator keeps the round’s starting normalization buffers and frozen tensors. The portal schedules the next round automatically. The originator can retry an unsuccessful aggregation.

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

Use Flower when multiple sites should train in parallel from the same weights in each round. Each site fits an SMP U-Net with a timm ResNet18 encoder, sends its trainable parameters and the number of local fields, then evaluates the weighted mean locally. Each site saves the final aggregate with its own normalization buffers. The returned loss describes local training data.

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

Each owner opens **Federated training**, selects `resnet18 / unet`, enters the local epochs and leaves uploads empty. A hospital can join while the coordinator is starting. It waits up to two minutes for the gRPC connection before training begins. The coordinator expects three hospitals and one round by default. Set `FLOWER_SITES` and `FLOWER_ROUNDS` for a different study and restart the coordinator.

The local demo uses a private Compose network. For inter-hospital deployment, configure site authentication at the gateway and TLS on the coordinator and clients. Set `FLOWER_CA` on clients and `FLOWER_CA`, `FLOWER_CERT`, `FLOWER_KEY` on the coordinator, with `FLOWER_DEMO_INSECURE` disabled. `FLOWER_ADDRESS` is the client destination and `FLOWER_LISTEN` is the server bind address. The coordinator receives each individual update. Secure aggregation and differential privacy require an additional protocol. [Flower documentation](https://flower.ai/docs/framework/)

The transport test runs a real gRPC coordinator and three hospital processes on loopback. It verifies that Alpha, Beta and Gamma each finish local training and receive identical aggregate weights. From `imaging/`, run `uv run --locked python -m unittest discover -s tests -p test_federation_transport.py`.
