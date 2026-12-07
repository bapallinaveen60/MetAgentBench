"""Label, mask, and patch-quality audits for precipitation tasks."""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np


def audit_npz_labels(path: str | Path, label_name: str = "precip_type", ignore_value: int = -99) -> dict[str, Any]:
    """Summarize label values and ignored-pixel prevalence for one NPZ file."""
    npz_path = Path(path)
    with np.load(npz_path, allow_pickle=False) as archive:
        if label_name not in archive.files:
            return {"path": str(npz_path), "valid": False, "errors": [f"missing array: {label_name}"]}
        labels = archive[label_name]
    values, counts = np.unique(labels, return_counts=True)
    total = int(labels.size)
    ignored = int(counts[values == ignore_value][0]) if ignore_value in values else 0
    class_counts = {str(int(value)): int(count) for value, count in zip(values, counts)}
    valid_counts = {key: value for key, value in class_counts.items() if int(key) != ignore_value}
    return {
        "path": str(npz_path),
        "shape": list(labels.shape),
        "dtype": str(labels.dtype),
        "unique_values": [int(value) for value in values],
        "class_counts": class_counts,
        "total_pixels": total,
        "ignored_value": ignore_value,
        "ignored_pixels": ignored,
        "ignored_fraction": ignored / total if total else 0.0,
        "valid_pixels": total - ignored,
        "valid_class_counts": valid_counts,
        "valid": total > 0 and bool(valid_counts),
    }


def audit_patch_quality(path: str | Path) -> dict[str, Any]:
    """Summarize quality fields in the corrected-patch manifest by split."""
    manifest_path = Path(path)
    with manifest_path.open("r", encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    numeric_fields = [
        "frac_cloudy",
        "shift_median_km",
        "shift_p95_km",
        "frac_ignore",
        "labels_valid",
        "labels_ignored",
        "frac_tir1_changed_1K",
        "seconds",
    ]
    by_split: dict[str, dict[str, Any]] = {}
    for split in sorted({row.get("split", "") for row in rows}):
        split_rows = [row for row in rows if row.get("split") == split]
        summary: dict[str, Any] = {"row_count": len(split_rows)}
        for field in numeric_fields:
            values = [float(row[field]) for row in split_rows if row.get(field, "") != ""]
            summary[field] = {
                "min": min(values) if values else None,
                "max": max(values) if values else None,
                "mean": sum(values) / len(values) if values else None,
            }
        by_split[split] = summary
    return {"path": str(manifest_path), "row_count": len(rows), "by_split": by_split, "valid": bool(rows)}


def compare_class_distributions(train: dict[str, Any], test: dict[str, Any]) -> dict[str, Any]:
    """Compare valid-label proportions without declaring a statistical result."""
    classes = sorted(set(train["valid_class_counts"]) | set(test["valid_class_counts"]), key=int)
    result = {}
    for class_name in classes:
        train_total = train["valid_pixels"] or 1
        test_total = test["valid_pixels"] or 1
        result[class_name] = {
            "train_fraction": train["valid_class_counts"].get(class_name, 0) / train_total,
            "test_fraction": test["valid_class_counts"].get(class_name, 0) / test_total,
        }
    return result
