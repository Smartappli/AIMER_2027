"""Regenerate the small research fixture on geometric phantoms separate from the benchmark."""

import os
import random
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault("YOLO_OFFLINE", "true")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import torch
from fixtures import HERE, render
from safetensors.torch import save_file
from ultralytics import YOLO


def main():
    torch.manual_seed(274)
    rng = random.Random(274)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for split, n in [("train", 96), ("val", 24)]:
            imgdir, labeldir = root / "images" / split, root / "labels" / split
            imgdir.mkdir(parents=True)
            labeldir.mkdir(parents=True)
            for i in range(n):
                objects = []
                for x, y in rng.sample(
                    [
                        (8, 8),
                        (42, 8),
                        (77, 8),
                        (8, 46),
                        (42, 46),
                        (77, 46),
                        (8, 79),
                        (42, 79),
                        (77, 79),
                    ],
                    rng.randint(1, 6),
                ):
                    left, top = x + rng.randrange(7), y + rng.randrange(7)
                    size = rng.randint(15, 22)
                    objects.append((rng.randrange(2), left, top, left + size, top + size))
                render(128, 128, objects, i + (10_000 if split == "val" else 0)).save(
                    imgdir / f"{i}.png"
                )
                rows = [
                    f"{label} {(x + r) / 256} {(y + b) / 256} {(r - x) / 128} {(b - y) / 128}"
                    for label, x, y, r, b in objects
                ]
                (labeldir / f"{i}.txt").write_text("\n".join(rows) + "\n")
        data = root / "data.yaml"
        data.write_text(
            f"path: {root.as_posix()}\ntrain: images/train\nval: images/val\nnames: [cell, marker]\n"
        )
        model = YOLO(str(HERE / "tiny.yaml"))
        model.train(
            data=str(data),
            epochs=80,
            imgsz=128,
            batch=16,
            workers=0,
            device="cpu",
            amp=False,
            pretrained=False,
            seed=274,
            deterministic=True,
            plots=False,
            project=str(root / "run"),
            name="phantoms",
            optimizer="AdamW",
            lr0=0.003,
            mosaic=0,
            scale=0.12,
            translate=0.04,
            hsv_h=0,
            hsv_s=0.05,
            hsv_v=0.1,
            fliplr=0.5,
            verbose=False,
        )
        best = YOLO(str(model.trainer.best))
        tensors = {
            k: (v.half() if v.is_floating_point() else v).detach().cpu().contiguous()
            for k, v in best.model.state_dict().items()
        }
        save_file(
            tensors,
            str(HERE / "phantoms.safetensors"),
            metadata={"dataset": "generated-shapes-train-v1", "seed": "274"},
        )


if __name__ == "__main__":
    main()
