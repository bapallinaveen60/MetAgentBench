"""Deterministic role-based coordinator for the pilot benchmark."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from metagentbench.pilot_checks import evaluate_instance
from metagentbench.runner import inventory_path


ROLE_BY_TASK = {
    "DD-01": ["coordinator", "data_steward", "verifier"],
    "PP-02": ["coordinator", "data_steward", "processing_agent", "verifier"],
    "DF-01": ["coordinator", "processing_agent", "science_analyst", "verifier"],
    "SA-02": ["coordinator", "science_analyst", "verifier"],
    "SV-03": ["coordinator", "data_steward", "verifier"],
}


def _evidence_for_role(instance: dict[str, Any], role: str, project_root: Path) -> dict[str, Any]:
    if role == "data_steward":
        return {"input_inventory": [inventory_path(path) for path in instance["input_files"]]}
    if role in {"processing_agent", "science_analyst"}:
        evidence = evaluate_instance(instance, project_root)
        return {"automated_check_evidence": evidence["automated_check"]}
    if role == "verifier":
        evidence = evaluate_instance(instance, project_root)
        return {"verification": evidence["automated_check"]}
    return {"delegated_roles": ROLE_BY_TASK[instance["task_id"]][1:]}


def run_coordinated_instance(instance: dict[str, Any], project_root: str | Path, run_root: str | Path) -> dict[str, Any]:
    """Run deterministic role stubs and write evidence-only artifacts."""
    project_path = Path(project_root)
    instance_root = Path(run_root) / instance["instance_id"]
    artifacts_root = instance_root / "artifacts"
    artifacts_root.mkdir(parents=True, exist_ok=True)
    trace: list[dict[str, Any]] = []
    roles = ROLE_BY_TASK[instance["task_id"]]
    for role in roles:
        trace.append({"event": "role_started", "role": role, "timestamp": datetime.now(timezone.utc).isoformat()})
        evidence = _evidence_for_role(instance, role, project_path)
        role_output = {
            "instance_id": instance["instance_id"],
            "role": role,
            "status": "evidence_collected",
            "evidence": evidence,
            "claims": [],
            "assumptions": [],
            "review_status": "pending",
        }
        (artifacts_root / f"{role}.json").write_text(json.dumps(role_output, indent=2) + "\n", encoding="utf-8")
        trace.append({"event": "role_completed", "role": role, "timestamp": datetime.now(timezone.utc).isoformat(), "claim_count": 0})
    verification = evaluate_instance(instance, project_path)
    trace.append({"event": "verification_completed", "timestamp": datetime.now(timezone.utc).isoformat(), "valid": verification["automated_check"]["valid"]})
    (instance_root / "agent_trace.jsonl").write_text("\n".join(json.dumps(entry) for entry in trace) + "\n", encoding="utf-8")
    return {
        "instance_id": instance["instance_id"],
        "task_id": instance["task_id"],
        "roles": roles,
        "verification_valid": verification["automated_check"]["valid"],
        "artifact_directory": str(artifacts_root),
        "review_status": "pending",
        "ground_truth_status": "pending",
    }


def run_single_agent_instance(instance: dict[str, Any], project_root: str | Path, run_root: str | Path) -> dict[str, Any]:
    """Run one deterministic evidence-collecting role for comparison."""
    project_path = Path(project_root)
    instance_root = Path(run_root) / instance["instance_id"]
    artifacts_root = instance_root / "artifacts"
    artifacts_root.mkdir(parents=True, exist_ok=True)
    started_at = datetime.now(timezone.utc).isoformat()
    verification = evaluate_instance(instance, project_path)
    output = {
        "instance_id": instance["instance_id"],
        "role": "single_agent",
        "mode": "deterministic_evidence_only_stub",
        "input_inventory": [inventory_path(path) for path in instance["input_files"]],
        "verification": verification["automated_check"],
        "claims": [],
        "assumptions": [],
        "review_status": "pending",
    }
    (artifacts_root / "single_agent.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    trace = [
        {"event": "single_agent_started", "timestamp": started_at},
        {"event": "evidence_collected", "timestamp": datetime.now(timezone.utc).isoformat()},
        {"event": "verification_completed", "timestamp": datetime.now(timezone.utc).isoformat(), "valid": verification["automated_check"]["valid"]},
        {"event": "human_review_pending", "timestamp": datetime.now(timezone.utc).isoformat()},
    ]
    (instance_root / "single_agent_trace.jsonl").write_text("\n".join(json.dumps(entry) for entry in trace) + "\n", encoding="utf-8")
    return {
        "instance_id": instance["instance_id"],
        "task_id": instance["task_id"],
        "verification_valid": verification["automated_check"]["valid"],
        "review_status": "pending",
        "ground_truth_status": "pending",
    }
