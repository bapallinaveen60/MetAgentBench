"""Audit precipitation labels, ignored pixels, and patch quality fields."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.labels import audit_npz_labels, audit_patch_quality, compare_class_distributions


PROJECT_ROOT = Path(__file__).resolve().parents[1]
INSAT_ROOT = Path(r"D:\Projects\@GeoVision\Insat_data")
REPORT_PATH = PROJECT_ROOT / "data" / "catalog" / "label_audit.json"


def main() -> None:
    train = audit_npz_labels(INSAT_ROOT / "unet_colab" / "data" / "train.npz")
    test = audit_npz_labels(INSAT_ROOT / "unet_colab" / "data" / "test.npz")
    quality = audit_patch_quality(INSAT_ROOT / "unet_patches" / "corrected" / "manifest.csv")
    report = {
        "label_name": "precip_type",
        "ignore_value": -99,
        "train": train,
        "test": test,
        "class_distribution_comparison": compare_class_distributions(train, test),
        "patch_quality": quality,
        "alignment_status": "schema_aligned_only; pixel_value_equivalence_not_checked",
        "ground_truth_status": "packed_label_mapping_verified_from_local_training_code; raw_product_mapping_kept_separate",
        "valid": train["valid"] and test["valid"] and quality["valid"],
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "report": str(REPORT_PATH),
        "valid": report["valid"],
        "train_values": train.get("unique_values", []),
        "test_values": test.get("unique_values", []),
        "train_ignored_fraction": train.get("ignored_fraction"),
        "test_ignored_fraction": test.get("ignored_fraction"),
    }, indent=2))
    if not report["valid"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
