"""Run task-specific pilot checks and write candidate reference artifacts."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.pilot_checks import evaluate_instance
from metagentbench.runner import load_pilot


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PILOT_PATH = PROJECT_ROOT / "benchmark" / "pilot_instances.yaml"
OUTPUT_ROOT = PROJECT_ROOT / "data" / "catalog" / "pilot_reference"


def main() -> None:
    document = load_pilot(PILOT_PATH)
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    results = [evaluate_instance(instance, PROJECT_ROOT) for instance in document["instances"]]
    for result in results:
        path = OUTPUT_ROOT / f"{result['instance_id']}.json"
        path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    summary = {
        "pilot_version": document["pilot_version"],
        "instance_count": len(results),
        "automated_checks_passed": sum(result["automated_check"]["valid"] for result in results),
        "human_review_status": "pending",
        "reference_status": "candidate_pending_human_review",
    }
    (OUTPUT_ROOT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    if summary["automated_checks_passed"] != summary["instance_count"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
