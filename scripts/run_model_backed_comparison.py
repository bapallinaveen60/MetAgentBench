"""Run the model-backed single-agent and multi-agent pilot arms."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.agents import run_model_coordinated_instance, run_model_single_agent_instance
from metagentbench.model_runtime import create_backend, load_runtime_config
from metagentbench.runner import load_pilot


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "configs" / "agent_runtime.yaml"
PILOT_PATH = PROJECT_ROOT / "benchmark" / "pilot_instances.yaml"
RUN_ROOT = PROJECT_ROOT / "data" / "runs" / f"model-backed-comparison-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"


def main() -> None:
    runtime_config = load_runtime_config(CONFIG_PATH)
    backend = create_backend(runtime_config)
    pilot = load_pilot(PILOT_PATH)
    rows = []
    for instance in pilot["instances"]:
        print(f"Running {instance['instance_id']}...", flush=True)
        single = run_model_single_agent_instance(instance, PROJECT_ROOT, RUN_ROOT / "single_agent", backend, runtime_config=runtime_config)
        single["arm"] = "single_agent"
        multi = run_model_coordinated_instance(instance, PROJECT_ROOT, RUN_ROOT / "multi_agent", backend, runtime_config=runtime_config)
        multi["arm"] = "multi_agent"
        rows.extend([single, multi])
    summary = {
        "run_root": str(RUN_ROOT), "pilot_version": pilot["pilot_version"], "instance_count": len(pilot["instances"]),
        "comparison_status": "model_backed_pilot_pending_human_review_no_scientific_claims", "rows": rows,
    }
    RUN_ROOT.mkdir(parents=True, exist_ok=True)
    (RUN_ROOT / "comparison_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"run_root": summary["run_root"], "instance_count": summary["instance_count"], "comparison_status": summary["comparison_status"]}, indent=2))


if __name__ == "__main__":
    main()
