"""Class-aware instance matching and per-field count error."""

import math
import statistics


def iou(a, b):
    common = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    area = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - common
    return common / area


def metrics(report, truth, classes):
    by_class = [{"tp": 0, "fp": 0, "fn": 0, "absolute_error": 0, "bias": 0} for _ in classes]
    fields = total_error = squared_error = exact_counts = 0
    for case, expected in zip(report["cases"], truth, strict=True):
        for plane, labels in zip(case["planes"], expected, strict=True):
            fields += 1
            count_error = plane["count"] - len(labels)
            total_error += abs(count_error)
            squared_error += count_error**2
            exact_counts += count_error == 0
            for idx, _name in enumerate(classes):
                local = by_class[idx]
                remaining = [row[1:] for row in labels if row[0] == idx]
                predicted = sorted(
                    (r for r in plane["instances"] if r["class_id"] == idx),
                    key=lambda r: -r["confidence"],
                )
                delta = len(predicted) - len(remaining)
                local["absolute_error"] += abs(delta)
                local["bias"] += delta
                for detection in predicted:
                    overlap, j = max(
                        ((iou(detection["bbox_xyxy"], box), j) for j, box in enumerate(remaining)),
                        default=(0, -1),
                    )
                    if overlap >= 0.5:
                        local["tp"] += 1
                        remaining.pop(j)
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
    return {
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
