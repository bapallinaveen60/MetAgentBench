"""Run Option A >72h split-boundary sensitivity baselines alongside full-split references."""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.audits import buffered_test_mask
from metagentbench.baselines import load_label_array, majority_baseline, nearest_centroid_baseline


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = Path(r"D:\Projects\@GeoVision\Insat_data\unet_colab\data")
REPORT_PATH = PROJECT_ROOT / "data" / "catalog" / "split_sensitivity_baseline.json"
TASKS = ("fourclass", "stratconv", "rain")


def _summarize_metrics(result: dict) -> dict:
    return {
        "test_valid_pixels": result["test_valid_pixels"],
        "accuracy": result["metrics"]["accuracy"],
        "macro_f1": result["metrics"]["macro_f1"],
        "per_class_f1": result["metrics"]["per_class_f1"],
        "per_class_csi": result["metrics"]["per_class_csi"],
    }


def main() -> None:
    train_npz = DATA_ROOT / "train.npz"
    test_npz = DATA_ROOT / "test.npz"
    buffer_info = buffered_test_mask(train_npz, test_npz, min_gap_hours=72.0)
    keep_mask = buffer_info["keep_mask"]

    train_labels = load_label_array(train_npz)
    test_labels_full = load_label_array(test_npz)
    test_labels_buffered = test_labels_full[keep_mask]

    majority_summary = {
        task: {
            "full_split": _summarize_metrics(majority_baseline(train_labels, test_labels_full, task)),
            "buffered_gt_72h": _summarize_metrics(majority_baseline(train_labels, test_labels_buffered, task)),
        }
        for task in TASKS
    }

    centroid_summary = {}
    with np.load(train_npz, allow_pickle=False) as tr, np.load(test_npz, allow_pickle=False) as te:
        for model in ("A", "B"):
            tr_feat = tr[f"x_{model}"]
            te_feat_full = te[f"x_{model}"]
            te_feat_buf = te_feat_full[keep_mask]
            centroid_summary[model] = {
                task: {
                    "full_split": _summarize_metrics(nearest_centroid_baseline(tr_feat, train_labels, te_feat_full, test_labels_full, task)),
                    "buffered_gt_72h": _summarize_metrics(nearest_centroid_baseline(tr_feat, train_labels, te_feat_buf, test_labels_buffered, task)),
                }
                for task in TASKS
            }

    report = {
        "policy": "option_a_72h_sensitivity_filter_approved",
        "external_files_modified": False,
        "buffer_summary": {k: v for k, v in buffer_info.items() if k != "keep_mask"},
        "majority_baseline": majority_summary,
        "nearest_centroid_baseline": centroid_summary,
        "interpretation": "deterministic split-boundary sensitivity reference; not a neural model or agent result",
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"report": str(REPORT_PATH), "buffer_summary": report["buffer_summary"]}, indent=2))


if __name__ == "__main__":
    main()
