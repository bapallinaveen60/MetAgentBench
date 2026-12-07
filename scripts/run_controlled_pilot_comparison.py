"""Run and score the evidence-only single/multi-agent pilot comparison."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.agents import run_coordinated_instance, run_single_agent_instance
from metagentbench.runner import load_pilot
from metagentbench.scoring import score_evidence_run


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PILOT_PATH = PROJECT_ROOT / "benchmark" / "pilot_instances.yaml"
RUN_ROOT = PROJECT_ROOT / "data" / "runs" / f"controlled-pilot-comparison-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"


def main() -> None:
    pilot = load_pilot(PILOT_PATH)
    rows = []
    for instance in pilot["instances"]:
        for arm, runner in (("single_agent", run_single_agent_instance), ("multi_agent", run_coordinated_instance)):
            result = runner(instance, PROJECT_ROOT, RUN_ROOT / arm)
            score = score_evidence_run(instance, RUN_ROOT / arm / instance["instance_id"], arm)
            (RUN_ROOT / arm / instance["instance_id"] / "workflow_score.json").write_text(json.dumps(score, indent=2) + "\n", encoding="utf-8")
            rows.append({"arm": arm, "result": result, "score": score})
    summary = {
        "run_root": str(RUN_ROOT),
        "pilot_version": pilot["pilot_version"],
        "instance_count": len(pilot["instances"]),
        "arm_count": 2,
        "row_count": len(rows),
        "comparison_status": "evidence_only_diagnostic_no_scientific_claims",
        "rows": rows,
    }
    (RUN_ROOT / "comparison_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: summary[key] for key in ("run_root", "instance_count", "arm_count", "row_count", "comparison_status")}, indent=2))


if __name__ == "__main__":
    main()
