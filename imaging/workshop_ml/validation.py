"""Evaluate a checkpoint with one hospital's independently administered reference data."""

import collections
import hashlib
import json
import math
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import torch
from safetensors import SafetensorError, safe_open
from safetensors.torch import load_file

from .quality_data import file_hash


class ReviewFailure(ValueError):
    """Fixed reason codes are safe to publish in the study audit."""


def alias(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", value):
        raise ReviewFailure("invalid_reference")
    return value


def reference_file(root, record, field):
    path = (root / record[field]).resolve(strict=True)
    if not path.is_relative_to(root) or file_hash(path) != record[field + "_sha256"]:
        raise ReviewFailure("reference_integrity")
    return path


def finite_number(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ReviewFailure("invalid_reference")
    return value


def check_inventory(meta, approved, threshold):
    samples = int(meta.get("training_examples", 0))
    counts = json.loads(meta.get("class_counts", "null"))
    if (
        samples < 1
        or samples != approved["samples"]
        or counts != approved["class_counts"]
        or not re.fullmatch("[0-9a-f]{64}", meta.get("data_fingerprint", ""))
        or meta["data_fingerprint"] != approved["fingerprint"]
    ):
        raise ReviewFailure("dataset_mismatch")
    if (
        len({alias(r) for r in approved["reviewers"]}) < 2
        or not approved["version"]
        or not approved["patients"]
        or not approved["image_hashes"]
        or not all(re.fullmatch("[0-9a-f]{64}", h) for h in approved["image_hashes"])
    ):
        raise ReviewFailure("annotation_review")
    shift = check_class_shift(
        counts,
        approved["previous_class_counts"],
        threshold,
        reviewed=approved.get("reviewed_drift") == approved["fingerprint"],
    )
    return samples, shift


def check_class_shift(counts, previous, threshold, *, reviewed=False):
    if (
        not previous
        or not counts
        or len(counts) != len(previous)
        or not all(type(n) is int and n >= 0 for n in counts + previous)
        or not sum(counts)
        or not sum(previous)
    ):
        raise ReviewFailure("invalid_inventory")
    shift = max(
        abs(a / sum(counts) - b / sum(previous)) for a, b in zip(counts, previous, strict=True)
    )
    if shift > threshold and not reviewed:
        raise ReviewFailure("class_drift")
    return shift


def relative_update(candidate, baseline):
    change = reference = 0.0
    with safe_open(candidate, framework="pt") as new, safe_open(baseline, framework="pt") as old:
        if set(new.keys()) != set(old.keys()):
            raise ReviewFailure("incompatible_model")
        for key in old.keys():
            a, b = new.get_tensor(key), old.get_tensor(key)
            if (
                a.shape != b.shape
                or a.dtype != b.dtype
                or not torch.isfinite(a).all()
                or not torch.isfinite(b).all()
            ):
                raise ReviewFailure("invalid_tensor")
            if b.is_floating_point():
                a, b = a.double(), b.double()
                change += (a - b).square().sum().item()
                reference += b.square().sum().item()
    ratio = math.sqrt(change) / max(math.sqrt(reference), 1e-12)
    if not math.isfinite(ratio):
        raise ReviewFailure("invalid_tensor")
    return ratio


def segmentation_scores(model, cases):
    from .training import Patches

    intersection = predicted = truth = 0
    with torch.inference_mode():
        for image, mask in Patches(cases):
            logits = model(image.unsqueeze(0))[0]
            if not torch.isfinite(logits).all():
                raise ReviewFailure("invalid_prediction")
            positive = logits > 0
            expected = mask.bool()
            intersection += (positive & expected).sum().item()
            predicted += positive.sum().item()
            truth += expected.sum().item()
    return {"dice": dice_from_counts(intersection, predicted, truth)}


def dice_from_counts(intersection, predicted, truth):
    if not truth:
        raise ReviewFailure("insufficient_reference")
    return 2 * intersection / (predicted + truth)


def check_update(result, change, limit):
    result["metrics"]["relative_update"] = change
    if change > limit:
        raise ReviewFailure("update_norm")


def warning_thresholds(corroboration, limits):
    if not isinstance(corroboration, dict):
        raise ReviewFailure("invalid_reference")
    thresholds = {}
    for metric, rule in corroboration.items():
        if metric not in {"dice", "recall", "mae"} or metric not in limits:
            raise ReviewFailure("invalid_reference")
        if isinstance(rule, dict):
            if rule.keys() != {"two_sites", "three_sites"}:
                raise ReviewFailure("invalid_reference")
            strong = finite_number(rule["two_sites"])
            weak = finite_number(rule["three_sites"])
            if not 0 < weak < strong < limits[metric]:
                raise ReviewFailure("invalid_reference")
            thresholds[metric] = ((metric, strong), (f"three_sites.{metric}", weak))
        else:
            threshold = finite_number(rule)
            if not 0 < threshold < limits[metric]:
                raise ReviewFailure("invalid_reference")
            thresholds[metric] = ((metric, threshold),)
    return thresholds


def study_corroboration(config, selection, model_profile, limits):
    """Resolve the requested vote rule from the hospital's pinned study policy."""
    if selection is None:
        return config.get("corroboration")
    if selection not in ("v2", "v3"):
        raise ReviewFailure("poisoning_profile_unavailable")
    if "poisoning_profiles" in config:
        profiles = config["poisoning_profiles"]
        rule = profiles.get(selection) if isinstance(profiles, dict) else None
    else:
        rule = config.get("corroboration")
    expected = {"mae", "recall"} if model_profile == "count" else {"dice"}
    if (
        not isinstance(rule, dict)
        or rule.keys() != expected
        or any(isinstance(value, dict) != (selection == "v3") for value in rule.values())
    ):
        raise ReviewFailure("poisoning_profile_unavailable")
    warning_thresholds(rule, limits)
    return rule


def compare_holdout(result, before, after, limits, corroboration=None):
    thresholds = warning_thresholds({} if corroboration is None else corroboration, limits)
    warnings = set()
    for device, scores in after.items():
        for metric, value in scores.items():
            ref = before[device][metric]
            result["metrics"].update(
                {f"{device}.{metric}.reference": ref, f"{device}.{metric}.candidate": value}
            )
            loss = value - ref if metric == "mae" else ref - value
            if loss > limits[metric]:
                result["reasons"].append(f"regression.{device}.{metric}")
            warnings.update(
                vote for vote, threshold in thresholds.get(metric, ()) if loss > threshold
            )
    if thresholds:
        if not all(metric in scores for metric in thresholds for scores in after.values()):
            raise ReviewFailure("invalid_reference")
        result["holdout_warnings"] = sorted(warnings)


def measure(profile, checkpoint, groups, meta, config):
    from .training import network

    if profile == "count":
        from .count_metrics import metrics
        from .counting import count, counter

        model = counter(os.environ["COUNT_WEIGHTS"])
        labels = [model.names[i] for i in range(len(model.names))]
        from .site_training import detector_identity

        if any(meta.get(k) != v for k, v in detector_identity(model).items()):
            raise ReviewFailure("incompatible_model")
        model.model.load_state_dict(load_file(str(checkpoint)), strict=True)
        measured = {}
        with TemporaryDirectory() as tmp:
            for device, cases in groups.items():
                report = count(
                    cases,
                    model,
                    Path(tmp) / "counts.json",
                    lambda *_: None,
                    **config.get("count_options", {}),
                )
                scores = metrics(report, [c["planes"] for c in cases], labels)
                if scores["recall"] is None:
                    raise ReviewFailure("insufficient_reference")
                measured[device] = {"recall": scores["recall"], "mae": scores["mae"]}
        return measured
    decoder, encoder = profile.split("-", 1)
    if meta["task"] != "binary-segmentation" or (meta["encoder"], meta["decoder"]) != (
        encoder,
        decoder,
    ):
        raise ReviewFailure("incompatible_model")
    model = network(encoder, decoder)
    model.load_state_dict(load_file(str(checkpoint)), strict=True)
    model.eval()
    return {device: segmentation_scores(model, cases) for device, cases in groups.items()}


def evaluate(context, candidate, parent, site, root):
    root = Path(root).resolve()
    result = {"reasons": [], "metrics": {}, "samples": 0}
    try:
        profile = alias(context["profile"])
        folder = (root / alias(context["policy"]) / profile).resolve(strict=True)
        if not folder.is_relative_to(root):
            raise ReviewFailure("invalid_reference")
        policy = (folder / "policy.json").read_bytes()
        config = json.loads(policy)
        result["policy_digest"] = hashlib.sha256(policy).hexdigest()
        pinned = context.get("previous_policies", {}).get(site)
        if pinned and pinned != result["policy_digest"]:
            raise ReviewFailure("policy_changed")
        limits = {k: finite_number(v) for k, v in config["limits"].items()}
        selected = context.get("poisoning_profile")
        corroboration = study_corroboration(config, selected, profile, limits)
        with safe_open(candidate, framework="pt") as source:
            meta = source.metadata() or {}
        datasets = config["datasets"]
        if context["origin"] == site and not context["aggregate"]:
            approved = datasets.get(context["dataset"])
            if not approved:
                raise ReviewFailure("unreviewed_dataset")
            result["samples"], shift = check_inventory(meta, approved, limits["class_shift"])
            result["metrics"]["class_shift"] = shift
            result["data_version"] = alias(approved["version"])
        baseline = parent or reference_file(folder, config, "baseline")
        check_update(result, relative_update(candidate, baseline), limits["relative_update"])
        training_patients = {p for ds in datasets.values() for p in ds["patients"]}
        training_images = {h for ds in datasets.values() for h in ds["image_hashes"]}
        holdout_images = set()
        groups = collections.defaultdict(list)
        for record in config["holdout"]:
            if (
                not record["patient"]
                or record["patient"] in training_patients
                or record["image_sha256"] in training_images
            ):
                raise ReviewFailure("patient_overlap")
            case = {"image": reference_file(folder, record, "image")}
            image_digest = record["image_sha256"]
            if image_digest in holdout_images:
                raise ReviewFailure("duplicate_holdout_image")
            holdout_images.add(image_digest)
            if profile == "count":
                case["planes"] = record["planes"]
            else:
                case["mask"] = reference_file(folder, record, "mask")
            device = alias(record["device"])
            groups[device].append(case)
        if not groups:
            raise ReviewFailure("insufficient_reference")
        with safe_open(baseline, framework="pt") as source:
            base_meta = source.metadata() or {}
        before = measure(profile, baseline, groups, base_meta, config)
        after = measure(profile, candidate, groups, meta, config)
        compare_holdout(result, before, after, limits, corroboration)
        if selected is not None:
            result["poisoning_profile"] = selected
    except ReviewFailure as error:
        result["reasons"].append(str(error))
    except OSError, ValueError, KeyError, TypeError, RuntimeError, OverflowError, SafetensorError:
        result["reasons"].append("unverifiable")
    return result
