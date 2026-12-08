import albumentations as A
import cv2
import numpy as np
import segmentation_models_pytorch as smp
import timm
import torch
from albumentations.pytorch import ToTensorV2
from safetensors.torch import save_file
from torch.utils.data import DataLoader, Dataset

from .images import binary_mask, open_image, rgb, windows


class Patches(Dataset):
    def __init__(self, cases, size=128, tile=512, *, augmentation_seed=None):
        self.items = []
        transforms = [A.Resize(size, size)]
        if augmentation_seed is not None:
            transforms.extend(
                [
                    A.Affine(
                        translate_percent=(-0.08, 0.08),
                        interpolation=cv2.INTER_LINEAR,
                        mask_interpolation=cv2.INTER_NEAREST,
                        fill=0,
                        fill_mask=0,
                        p=1,
                    ),
                    A.RandomBrightnessContrast(brightness_limit=0.08, contrast_limit=0.08, p=0.5),
                ]
            )
        transforms.extend([A.Normalize(mean=(0, 0, 0), std=(1, 1, 1)), ToTensorV2()])
        self.transform = A.Compose(transforms, seed=augmentation_seed)
        for case in cases:
            with open_image(case["image"]) as image, open_image(case["mask"], mask=True) as mask:
                if (
                    (image.width, image.height, image.planes)
                    != (mask.width, mask.height, mask.planes)
                    or (image.affine is None) != (mask.affine is None)
                    or (image.affine is not None and not np.allclose(image.affine, mask.affine))
                ):
                    raise ValueError("Image and mask must share a pixel grid and orientation")
                self.items.extend((case, window) for window in windows(image, tile))
        if not self.items:
            raise ValueError("Empty dataset")

    def __len__(self):
        return len(self.items)

    def __getitem__(self, index):
        case, window = self.items[index]
        with open_image(case["image"]) as image, open_image(case["mask"], mask=True) as mask:
            pair = self.transform(
                image=rgb(image.region(*window)), mask=binary_mask(mask.region(*window))
            )
        return pair["image"], pair["mask"].unsqueeze(0).float()


def network(encoder="resnet18", decoder="unet"):
    if not timm.is_model(encoder):
        raise ValueError("Unknown timm encoder")
    return smp.create_model(
        decoder,
        encoder_name=f"tu-{encoder}",
        encoder_weights=None,
        in_channels=3,
        classes=1,
        activation=None,
    )


def train(model, dataset, epochs, progress, device="cpu", *, tracking=None, first_epoch=0):
    if not 1 <= epochs <= 100:
        raise ValueError("Invalid epoch count")
    loader = DataLoader(dataset, batch_size=2, shuffle=True)
    total = epochs * len(loader)
    progress(0, total)
    model.to(device).train()
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.0003)
    loss_fn = torch.nn.BCEWithLogitsLoss()
    done = 0
    for epoch in range(1, epochs + 1):
        sum_loss = 0.0
        for images, masks in loader:
            optimizer.zero_grad(set_to_none=True)
            loss = loss_fn(model(images.to(device)), masks.to(device))
            if not torch.isfinite(loss):
                raise ValueError("Non-finite training loss")
            loss.backward()
            optimizer.step()
            if tracking:
                sum_loss += loss.detach().item() * len(images)
            done += 1
            progress(done, total)
        if tracking:
            tracking.metric("train_bce", sum_loss / len(dataset), first_epoch + epoch)
    return model.cpu()


def save_model(model, path, encoder, decoder, training_examples=None, provenance=None):
    save_model_state(model.state_dict(), path, encoder, decoder, training_examples, provenance)


def save_model_state(state, path, encoder, decoder, training_examples=None, provenance=None):
    metadata = {"encoder": encoder, "decoder": decoder, "task": "binary-segmentation"}
    if training_examples is not None:
        metadata["training_examples"] = str(training_examples)
    if provenance:
        metadata.update(provenance)
    save_file(
        {k: v.detach().cpu().contiguous() for k, v in state.items()},
        str(path),
        metadata=metadata,
    )
