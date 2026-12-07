"""Run the gated 25-task single-agent and multi-agent comparison."""

import argparse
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
STUDY_PATH = PROJECT_ROOT / "benchmark" / "study_instances.yaml"
GATE_PATH = PROJECT_ROOT / "data" / "catalog" / "study_reference" / "review_gate.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config-path", type=Path, default=CONFIG_PATH)
    parser.add_argument("--study-path", type=Path, default=STUDY_PATH)
    parser.add_argument("--gate-path", type=Path, default=GATE_PATH)
    parser.add_argument("--run-root", type=Path, default=None)
    parser.add_argument("--instance-ids", nargs="*", default=None, help="Optional subset of instance IDs to run")
    parser.add_argument("--resume", action="store_true", help="Skip instances that already have both arm traces")
    parser.add_argument("--allow-unreviewed", action="store_true")
    return parser.parse_args()


def check_reference_gate(gate_path: Path) -> dict:
    if not gate_path.exists():
        raise SystemExit(f"Study reference gate missing: {gate_path}")
    gate = json.loads(gate_path.read_text(encoding="utf-8"))
    if gate.get("status") != "approved_for_reference_promotion":
        raise SystemExit(
            f"Study reference gate is {gate.get('status')!r} "
            f"({gate.get('approved_count', 0)}/{gate.get('candidate_count', 0)} approved); "
            "complete human review before running the 25-task study."
        )
    return gate


def main() -> None:
    args = parse_args()
    if not args.allow_unreviewed:
        check_reference_gate(args.gate_path)

    run_root = args.run_root or (
        PROJECT_ROOT / "data" / "runs" / f"study-comparison-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    )
    runtime_config = load_runtime_config(args.config_path)
    backend = create_backend(runtime_config)
    study = load_pilot(args.study_path)
    selected = set(args.instance_ids) if args.instance_ids else None
    instances = [inst for inst in study["instances"] if selected is None or inst["instance_id"] in selected]
    run_root.mkdir(parents=True, exist_ok=True)

    summary_path = run_root / "comparison_summary.json"
    existing_rows = {}
    if args.resume and summary_path.exists():
        for row in json.loads(summary_path.read_text(encoding="utf-8")).get("rows", []):
            existing_rows[(row["arm"], row["instance_id"])] = row

    rows = []
    for instance in instances:
        iid = instance["instance_id"]
        single_done = (run_root / "single_agent" / iid / "single_agent_trace.jsonl").exists()
        multi_done = (run_root / "multi_agent" / iid / "agent_trace.jsonl").exists()
        if args.resume and single_done and multi_done and ("single_agent", iid) in existing_rows and ("multi_agent", iid) in existing_rows:
            print(f"Skipping completed {iid}...", flush=True)
            rows.extend([existing_rows[("single_agent", iid)], existing_rows[("multi_agent", iid)]])
            continue
        print(f"Running {iid}...", flush=True)
        single = run_model_single_agent_instance(
            instance, PROJECT_ROOT, run_root / "single_agent", backend, runtime_config=runtime_config
        )
        single["arm"] = "single_agent"
        multi = run_model_coordinated_instance(
            instance, PROJECT_ROOT, run_root / "multi_agent", backend, runtime_config=runtime_config
        )
        multi["arm"] = "multi_agent"
        rows.extend([single, multi])
        summary = {
            "run_root": str(run_root),
            "study_version": study.get("study_version"),
            "instance_count": len(instances),
            "completed_instance_count": len(rows) // 2,
            "comparison_status": "study_run_pending_human_review_no_scientific_claims",
            "rows": rows,
        }
        summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({"run_root": str(run_root), "instance_count": len(instances), "row_count": len(rows)}, indent=2))


if __name__ == "__main__":
    main()
