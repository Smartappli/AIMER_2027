"""Pair clear and three-party BGV model averages on the same held-out images."""

import os
from contextlib import ExitStack
from copy import deepcopy
from itertools import combinations
from pathlib import Path
from statistics import fmean
from tempfile import TemporaryDirectory

import torch
from flwr.server.strategy.aggregate import aggregate
from safetensors import safe_open
from safetensors.torch import load_file, save_file
from workshop_ml.averaging import average_checkpoints, capped_weights
from workshop_ml.secure_protocol import crypto
from workshop_ml.secure_round import check_sum, encode_candidate, identity, layout

METHODS = ("raw", "capped", "bgv")


def aggregate_models(root, model, parent, paths, samples):
    """Write all averages of the same three compatible CPU checkpoints in a fresh directory."""
    root = Path(root)
    if len(paths) != 3 or len(samples) != 3:
        raise ValueError("The collective opening requires exactly three site checkpoints")
    if any(type(n) is not int or not 1 <= n <= 1_000_000 for n in samples):
        raise ValueError("Training sample count outside the reviewed interval")
    root.mkdir(exist_ok=True, parents=True)
    output = {method: root / f"{method}.safetensors" for method in METHODS}
    if any(path.exists() for path in output.values()):
        raise FileExistsError("Use a fresh destination for the three aggregate checkpoints")
    names = layout(model)
    if not names:
        raise ValueError("The model has no eligible floating-point parameters")
    weights = capped_weights(samples)
    # Production clear FedAvg validates architecture, precision and recorded sample counts.
    average_checkpoints(model, parent, paths, output["capped"], lambda *_: None, samples)
    # Use the same Flower arithmetic and storage precision under raw sample weights.
    with ExitStack() as stack:
        sources = [stack.enter_context(safe_open(p, framework="pt")) for p in paths]
        base = stack.enter_context(safe_open(parent, framework="pt"))
        raw = load_file(parent)
        for name in names:
            updates = [
                ([source.get_tensor(name).double().numpy()], n)
                for source, n in zip(sources, samples, strict=True)
            ]
            raw[name] = torch.from_numpy(aggregate(updates)[0]).to(raw[name].dtype)
        save_file(
            raw, output["raw"], metadata={**identity(base), "training_examples": str(sum(samples))}
        )

    # Use the workshop encoder, collective key, public weighted sum, three opening
    # shares and verified checkpoint exporter. Keep private shares out of the report.
    with TemporaryDirectory(dir=root) as folder:
        scratch = Path(folder)
        sites = [scratch / f"site-{i}" for i in range(3)]
        for site in sites:
            site.mkdir()
        seed, key = scratch / "seed", scratch / "public-key"
        seed.write_bytes(os.urandom(32))
        for site in sites:
            crypto("keyshare", seed, site / "private", site / "public-share")
        crypto("collect-key", seed, *(s / "public-share" for s in sites), key)
        for site, path, n in zip(sites, paths, samples, strict=True):
            encode_candidate(path, parent, names, n, site / "input")
            crypto("encrypt", key, site / "input", site / "cipher")
        total, opened = scratch / "weighted-sum", scratch / "opened"
        crypto("sum", ",".join(map(str, weights)), *(s / "cipher" for s in sites), total)
        for site in sites:
            crypto("partial", site / "private", total, site / "opening-share")
        crypto("open", total, *(s / "opening-share" for s in sites), opened)
        check_sum(parent, paths, names, weights, opened, output["bgv"], samples)
    return output


def paired_image(models, image_id, image, target):
    if image.ndim != 3 or target.ndim != 2 or image.shape[-2:] != target.shape:
        raise ValueError(f"{image_id}: input and reference must share a nonempty spatial grid")
    if not target.numel() or target.dtype != torch.bool or not torch.isfinite(image).all():
        raise ValueError(f"{image_id}: invalid reference or nonfinite input")
    truth = int(target.sum())
    row = {
        "image_id": image_id,
        "pixels": target.numel(),
        "reference_pixels": truth,
        "models": {},
        "comparisons": {},
    }
    probabilities, masks = {}, {}
    for method, model in models.items():
        logits = model(image.unsqueeze(0))
        if logits.shape != (1, 1, *target.shape) or not torch.isfinite(logits).all():
            raise ValueError(f"{image_id}: {method} returned invalid segmentation logits")
        logits = logits[0, 0]
        probabilities[method] = logits.sigmoid()
        masks[method] = logits > 0
        predicted = int(masks[method].sum())
        intersection = int((masks[method] & target).sum())
        denominator = truth + predicted
        row["models"][method] = {
            "foreground_pixels": predicted,
            "intersection_pixels": intersection,
            "dice": 2 * intersection / denominator if denominator else 1.0,
        }
    for before, after in combinations(METHODS, 2):
        delta = (probabilities[after].double() - probabilities[before].double()).abs()
        row["comparisons"][f"{before}_to_{after}"] = {
            "different_mask_pixels": int((masks[after] != masks[before]).sum()),
            "different_probability_pixels": int(torch.count_nonzero(delta)),
            "max_abs_probability_difference": float(delta.max()),
            "sum_abs_probability_difference": float(delta.sum()),
            "dice_difference": row["models"][after]["dice"] - row["models"][before]["dice"],
        }
    return row


@torch.inference_mode()
def evaluate_models(model, paths, examples):
    """Evaluate every checkpoint on each CPU image once, preserving image-level pairings."""
    if set(paths) != set(METHODS):
        raise ValueError("Expected raw, capped and bgv checkpoints")
    models = {}
    for method in METHODS:
        models[method] = deepcopy(model).cpu().eval()
        models[method].load_state_dict(load_file(paths[method]), strict=True)
    seen, rows = set(), []
    for image_id, image, target in examples:
        if not isinstance(image_id, str) or not image_id or image_id in seen:
            raise ValueError("Evaluation images need distinct nonempty public identifiers")
        seen.add(image_id)
        rows.append(paired_image(models, image_id, image.cpu(), target.cpu()))
    if not rows:
        raise ValueError("At least one held-out image is required")
    pixels = sum(row["pixels"] for row in rows)
    truth = sum(row["reference_pixels"] for row in rows)
    summary = {"images": len(rows), "pixels": pixels, "models": {}, "comparisons": {}}
    for method in METHODS:
        scores = [row["models"][method] for row in rows]
        predicted = sum(s["foreground_pixels"] for s in scores)
        intersection = sum(s["intersection_pixels"] for s in scores)
        summary["models"][method] = {
            "mean_image_dice": fmean(s["dice"] for s in scores),
            "pooled_dice": 2 * intersection / (predicted + truth) if truth else None,
        }
    for pair in rows[0]["comparisons"]:
        diffs = [row["comparisons"][pair] for row in rows]
        summary["comparisons"][pair] = {
            "different_masks": sum(d["different_mask_pixels"] > 0 for d in diffs),
            "different_mask_pixels": sum(d["different_mask_pixels"] for d in diffs),
            "different_probability_pixels": sum(d["different_probability_pixels"] for d in diffs),
            "max_abs_probability_difference": max(
                d["max_abs_probability_difference"] for d in diffs
            ),
            "mean_abs_probability_difference": sum(
                d["sum_abs_probability_difference"] for d in diffs
            )
            / pixels,
            "mean_paired_dice_difference": fmean(d["dice_difference"] for d in diffs),
        }
    return {
        "threshold": "Foreground iff the single-channel logit is strictly greater than zero.",
        "empty_mask_rule": "Image Dice is one if both masks are empty. Pooled Dice is undefined without reference foreground.",
        "summary": summary,
        "per_image": rows,
    }
