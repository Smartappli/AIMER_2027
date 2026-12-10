"""Class-aware instance matching and per-field count error."""

import math
import statistics


def iou(a, b):
    common = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    area = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - common
    return common / area


def match_box(box, remaining, threshold):
    overlap, index = max(((iou(box, ref), j) for j, ref in enumerate(remaining)), default=(0, -1))
    return (remaining.pop(index), overlap) if overlap >= threshold else (None, 0)


def metrics(report, truth, classes, *, localization=False):
    by_class = [{"tp": 0, "fp": 0, "fn": 0, "absolute_error": 0, "bias": 0} for _ in classes]
    fields = total_error = squared_error = exact_counts = 0
    tight_matches = 0
    matched_ious, center_errors = [], []
    density = {}
    for case, expected in zip(report["cases"], truth, strict=True):
        for plane, labels in zip(case["planes"], expected, strict=True):
            fields += 1
            count_error = plane["count"] - len(labels)
            total_error += abs(count_error)
            squared_error += count_error**2
            exact_counts += count_error == 0
            if localization:
                group = "empty" if not labels else "1-2" if len(labels) <= 2 else "3+"
                row = density.setdefault(group, {"fields": 0, "absolute_error": 0})
                row["fields"] += 1
                row["absolute_error"] += abs(count_error)
            for idx, _name in enumerate(classes):
                local = by_class[idx]
                remaining = [row[1:] for row in labels if row[0] == idx]
                tight_remaining = remaining.copy() if localization else []
                predicted = sorted(
                    (r for r in plane["instances"] if r["class_id"] == idx),
                    key=lambda r: -r["confidence"],
                )
                delta = len(predicted) - len(remaining)
                local["absolute_error"] += abs(delta)
                local["bias"] += delta
                for detection in predicted:
                    box = detection["bbox_xyxy"]
                    reference, overlap = match_box(box, remaining, 0.5)
                    if localization:
                        tight_reference, _ = match_box(box, tight_remaining, 0.75)
                        tight_matches += tight_reference is not None
                        if reference is not None:
                            matched_ious.append(overlap)
                            dx = (box[0] + box[2] - reference[0] - reference[2]) / 2
                            dy = (box[1] + box[3] - reference[1] - reference[3]) / 2
                            center_errors.append(math.hypot(dx, dy))
                    if reference is not None:
                        local["tp"] += 1
                    else:
                        local["fp"] += 1
                local["fn"] += len(remaining)
    if not fields:
        raise ValueError("The benchmark needs at least one annotated field")
    result = {}
    for name, row in zip(classes, by_class, strict=True):
        row["mae"] = row.pop("absolute_error") / fields
        row["bias"] /= fields
        result[name] = row
    tp, fp, fn = (sum(row[key] for row in by_class) for key in ("tp", "fp", "fn"))
    scores = {
        "fields": fields,
        "reference_instances": tp + fn,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "mae": total_error / fields,
        "rmse": math.sqrt(squared_error / fields),
        "exact_count_rate": exact_counts / fields,
        "macro_mae": statistics.mean(r["mae"] for r in by_class),
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "by_class": result,
    }
    if localization:
        scores.update(
            precision_iou75=tight_matches / (tp + fp) if tp + fp else None,
            recall_iou75=tight_matches / (tp + fn) if tp + fn else None,
            mean_matched_iou50=statistics.mean(matched_ious) if matched_ious else None,
            mean_center_error_px=statistics.mean(center_errors) if center_errors else None,
            count_by_density={
                key: {"fields": r["fields"], "mae": r["absolute_error"] / r["fields"]}
                for key, r in density.items()
            },
        )
    return scores
