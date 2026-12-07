# AIMER2027 · Medical imaging research workshop

[![Django checks](https://github.com/Smartappli/AIMER_2027/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Smartappli/AIMER_2027/actions/workflows/ci.yml)

Physicians and researchers can train binary segmentation models, count individual objects and look up the scientific evidence behind model families. Each hospital has a subdomain, an owner, a member roster and a private job queue. The portal supports English, French, Dutch and German.

Hospital owners can create departments or research teams, each with a subdomain, its own owner, membership and imaging jobs.

| Research task | Workflow |
| --- | --- |
| Binary segmentation | Pair each 2D image or DICOM slice with a mask. Albumentations transforms both together. A timm encoder and SMP decoder train in the same model. |
| Instance counting | A hospital-supplied Ultralytics detector or instance segmenter produces counts per class, plane and image, with confidence and pixel coordinates. |
| Federated training | Train at two or more sites using Flower. An optional encrypted file transport uses syft-flwr with independent SyftBox identities. |
| Model selection | Search a local literature index covering timm and SMP. Citations distinguish architectures, weight cards, families and related methods. |

## Local setup

Copy `.env.example` to `.env`. Supply separate random secrets, build the services and initialize the admin and private object bucket.

```sh
docker compose up -d --build
docker compose exec portal python manage.py initialize_workshop --email admin@example.org
```

Create hospitals and assign their owners in the [central admin](http://localhost:8000/admin/). The example workers serve `alpha.localhost` and `beta.localhost`. Owners submit jobs at `/atelier/`, follow their progress and download a JSON count report or a safetensors model. Members can browse the catalogue at `/modeles/`.

## Reproduce the counting benchmark

```sh
cd imaging
uv sync --locked --extra syft
uv run --locked --extra syft python -m benchmarks.count --baseline benchmarks/reference.json
```

The public fixture contains synthetic shapes. Measurements include per-class count errors, false positives, missed objects and repeated CPU timing. For hospital evaluation, run the private-manifest protocol locally using independently annotated cases and the intended checkpoint. [Benchmark protocol](docs/benchmark.md)

[Installation and operations](docs/exploitation.md) · [Imaging guide](docs/atelier.md) · [Federation and SyftBox](docs/federation.md) · [Contributing](CONTRIBUTING.md) · [Français](README.md) · [AGPL-3.0-only](LICENSE)
