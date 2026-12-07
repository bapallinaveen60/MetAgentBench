"""Run the deterministic single-agent pilot comparison arm."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.agents import run_single_agent_instance
from metagentbench.runner import load_pilot


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PILOT_PATH = PROJECT_ROOT / "benchmark" / "pilot_instances.yaml"
RUN_ROOT = PROJECT_ROOT / "data" / "runs" / f"single-agent-pilot-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"


def main() -> None:
    document = load_pilot(PILOT_PATH)
    results = [run_single_agent_instance(instance, PROJECT_ROOT, RUN_ROOT) for instance in document["instances"]]
    summary = {
        "pilot_version": document["pilot_version"],
        "run_root": str(RUN_ROOT),
        "instance_count": len(results),
        "verified_instances": sum(result["verification_valid"] for result in results),
        "arm_status": "deterministic_evidence_only_stub",
        "review_status": "pending",
        "ground_truth_status": "pending",
    }
    (RUN_ROOT / "single_agent_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    if summary["verified_instances"] != summary["instance_count"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
