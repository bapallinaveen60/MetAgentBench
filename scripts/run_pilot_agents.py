"""Run the deterministic multi-agent pilot coordinator."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.agents import run_coordinated_instance
from metagentbench.runner import load_pilot


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PILOT_PATH = PROJECT_ROOT / "benchmark" / "pilot_instances.yaml"
RUN_ROOT = PROJECT_ROOT / "data" / "runs" / f"agent-pilot-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"


def main() -> None:
    document = load_pilot(PILOT_PATH)
    results = [run_coordinated_instance(instance, PROJECT_ROOT, RUN_ROOT) for instance in document["instances"]]
    summary = {
        "pilot_version": document["pilot_version"],
        "run_root": str(RUN_ROOT),
        "instance_count": len(results),
        "verified_instances": sum(result["verification_valid"] for result in results),
        "review_status": "pending",
        "ground_truth_status": "pending",
        "agent_mode": "deterministic_role_stubs_evidence_only",
    }
    (RUN_ROOT / "agent_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    if summary["verified_instances"] != summary["instance_count"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
