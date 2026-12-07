"""Run the deterministic global-majority baseline on the study labels."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.baselines import load_label_array, majority_baseline


PROJECT_ROOT = Path(__file__).resolve().parents[1]
INSAT_ROOT = Path(r"D:\Projects\@GeoVision\Insat_data")
REPORT_PATH = PROJECT_ROOT / "data" / "catalog" / "majority_baseline.json"


def main() -> None:
    train_labels = load_label_array(INSAT_ROOT / "unet_colab" / "data" / "train.npz")
    test_labels = load_label_array(INSAT_ROOT / "unet_colab" / "data" / "test.npz")
    report = {
        "baseline": "global_train_label_majority",
        "data_policy": "packed_precip_type; -99 excluded per verified label semantics",
        "results": {
            task: majority_baseline(train_labels, test_labels, task)
            for task in ("fourclass", "stratconv", "rain")
        },
        "interpretation": "lower_bound_reference_only; no input features or agent reasoning used",
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        task: {
            "majority_class": result["majority_class_name"],
            "accuracy": result["metrics"]["accuracy"],
            "macro_f1": result["metrics"]["macro_f1"],
        }
        for task, result in report["results"].items()
    }, indent=2))


if __name__ == "__main__":
    main()
