"""Compare deterministic nearest-centroid baselines for x_A and x_B."""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.baselines import load_label_array, nearest_centroid_baseline


PROJECT_ROOT = Path(__file__).resolve().parents[1]
INSAT_ROOT = Path(r"D:\Projects\@GeoVision\Insat_data")
DATA_ROOT = INSAT_ROOT / "unet_colab" / "data"
REPORT_PATH = PROJECT_ROOT / "data" / "catalog" / "input_baseline.json"


def run_model(model: str, train_labels: np.ndarray, test_labels: np.ndarray) -> dict:
    with np.load(DATA_ROOT / "train.npz", allow_pickle=False) as train_archive:
        train_features = train_archive[f"x_{model}"]
        results = {}
        for task in ("fourclass", "stratconv", "rain"):
            with np.load(DATA_ROOT / "test.npz", allow_pickle=False) as test_archive:
                results[task] = nearest_centroid_baseline(train_features, train_labels, test_archive[f"x_{model}"], test_labels, task)
        return results


def main() -> None:
    train_labels = load_label_array(DATA_ROOT / "train.npz")
    test_labels = load_label_array(DATA_ROOT / "test.npz")
    report = {
        "baseline": "nearest_centroid_per_pixel",
        "features": "four INSAT brightness-temperature channels, packed float16 inputs",
        "label_policy": "verified packed labels; -99 excluded",
        "models": {model: run_model(model, train_labels, test_labels) for model in ("A", "B")},
        "interpretation": "deterministic input-aware reference; not a neural model or agent result",
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        model: {
            task: {
                "accuracy": result["metrics"]["accuracy"],
                "macro_f1": result["metrics"]["macro_f1"],
            }
            for task, result in tasks.items()
        }
        for model, tasks in report["models"].items()
    }, indent=2))


if __name__ == "__main__":
    main()
