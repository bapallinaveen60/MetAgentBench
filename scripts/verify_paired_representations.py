"""Verify paired x_A and x_B transformations, pixel differences, and mask parity."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.audits import verify_paired_representations


PROJECT_ROOT = Path(__file__).resolve().parents[1]
INSAT_ROOT = Path(r"D:\Projects\@GeoVision\Insat_data")
BT_PATCHES_ROOT = Path(r"D:\Projects\@GeoVision\PyGeoParallax-IN\U_net_info\data_trs\BT_patches")
CORRECTED_ROOT = INSAT_ROOT / "unet_patches" / "corrected"
REPORT_PATH = PROJECT_ROOT / "data" / "catalog" / "paired_representation_audit.json"


def main() -> None:
    report = verify_paired_representations(
        train_npz=INSAT_ROOT / "unet_colab" / "data" / "train.npz",
        test_npz=INSAT_ROOT / "unet_colab" / "data" / "test.npz",
        bt_patches_root=BT_PATCHES_ROOT if BT_PATCHES_ROOT.exists() else None,
        corrected_root=CORRECTED_ROOT if CORRECTED_ROOT.exists() else None,
        manifest_path=CORRECTED_ROOT / "manifest.csv",
        sample_count=50,
    )
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "report": str(REPORT_PATH),
                "valid": report["valid"],
                "train_mae_norm": report["splits"]["train"]["overall_mae_norm"],
                "test_mae_norm": report["splits"]["test"]["overall_mae_norm"],
                "source_check_valid": (report["source_transformation_check"] or {}).get("valid"),
                "manifest_reconcile": (report["manifest_reconciliation"] or {}).get("counts_reconcile"),
            },
            indent=2,
        )
    )
    if not report["valid"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
