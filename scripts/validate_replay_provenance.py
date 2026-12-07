"""Validate provenance completeness and replay readiness for an approved model-backed run."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.provenance import validate_run_provenance


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RUN_ID = "model-backed-comparison-20261207T180616Z"
DEFAULT_RUN_DIR = PROJECT_ROOT / "data" / "runs" / DEFAULT_RUN_ID
DEFAULT_PILOT_PATH = PROJECT_ROOT / "benchmark" / "pilot_instances.yaml"
DEFAULT_DATASETS_PATH = PROJECT_ROOT / "configs" / "datasets.yaml"
DEFAULT_OUT = PROJECT_ROOT / "data" / "catalog" / "replay_provenance_audit.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=DEFAULT_RUN_DIR)
    parser.add_argument("--pilot-path", type=Path, default=DEFAULT_PILOT_PATH)
    parser.add_argument("--datasets-path", type=Path, default=DEFAULT_DATASETS_PATH)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--skip-hash-verify", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    report = validate_run_provenance(
        run_root=args.run_dir,
        pilot_path=args.pilot_path,
        datasets_config_path=args.datasets_path,
        verify_small_file_hashes=not args.skip_hash_verify,
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "report": str(args.out),
                "run_id": report["run_id"],
                "row_count": report["row_count"],
                "provenance_valid_count": report["provenance_valid_count"],
                "fully_replayable_count": report["fully_replayable_count"],
                "all_provenance_valid": report["all_provenance_valid"],
                "all_fully_replayable": report["all_fully_replayable"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
