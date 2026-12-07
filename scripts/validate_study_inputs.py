"""Run the study data validation gates on the configured external inputs."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.data import validate_paired_npz, validate_patch_manifest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
INSAT_ROOT = Path(r"D:\Projects\@GeoVision\Insat_data")
REPORT_PATH = PROJECT_ROOT / "data" / "catalog" / "input_validation.json"


def main() -> None:
    paired = validate_paired_npz(
        INSAT_ROOT / "unet_colab" / "data" / "train.npz",
        INSAT_ROOT / "unet_colab" / "data" / "test.npz",
    )
    manifest = validate_patch_manifest(
        INSAT_ROOT / "unet_patches" / "corrected" / "manifest.csv",
        INSAT_ROOT / "unet_patches" / "corrected",
    )
    report = {"paired_npz": paired, "corrected_manifest": manifest, "valid": paired["valid"] and manifest["valid"]}
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"report": str(REPORT_PATH), "valid": report["valid"], "errors": paired["errors"] + manifest["errors"]}, indent=2))
    if not report["valid"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
