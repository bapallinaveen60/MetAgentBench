"""Run geographic, orbital, and temporal near-duplicate leakage review on the study splits."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.audits import audit_geographic_leakage


PROJECT_ROOT = Path(__file__).resolve().parents[1]
INSAT_ROOT = Path(r"D:\Projects\@GeoVision\Insat_data")
BT_PATCHES_ROOT = Path(r"D:\Projects\@GeoVision\PyGeoParallax-IN\U_net_info\data_trs\BT_patches")
REPORT_PATH = PROJECT_ROOT / "data" / "catalog" / "geographic_leakage_audit.json"


def main() -> None:
    report = audit_geographic_leakage(
        train_npz=INSAT_ROOT / "unet_colab" / "data" / "train.npz",
        test_npz=INSAT_ROOT / "unet_colab" / "data" / "test.npz",
        bt_patches_root=BT_PATCHES_ROOT if BT_PATCHES_ROOT.exists() else None,
        near_time_hours=72.0,
        near_distance_km=100.0,
    )
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "report": str(REPORT_PATH),
                "status": report["status"],
                "valid": report["valid"],
                "overlap_checks": {
                    "scene_overlap_count": report["overlap_checks"]["scene_overlap_count"],
                    "patch_overlap_count": report["overlap_checks"]["patch_overlap_count"],
                    "gpm_orbit_overlap_count": report["overlap_checks"]["gpm_orbit_overlap_count"],
                    "insat_calendar_date_overlap_count": report["overlap_checks"]["insat_calendar_date_overlap_count"],
                    "near_time_scene_pair_count": report["overlap_checks"]["near_time_scene_pair_count"],
                },
                "spatiotemporal_near_duplicate_count": report["geospatial_checks"].get("spatiotemporal_near_duplicate_count"),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
