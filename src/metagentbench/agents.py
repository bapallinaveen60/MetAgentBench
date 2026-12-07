"""Deterministic role-based coordinator for the pilot benchmark."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from metagentbench.pilot_checks import evaluate_instance
from metagentbench.model_runtime import AgentBackend, AgentRequest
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


def _model_prompt(instance: dict[str, Any], role: str, evidence: dict[str, Any], instruction: str) -> str:
    return (
        f"You are the {role} in MetAgentBench task {instance['instance_id']}. {instruction}\n"
        "Use only the supplied evidence. Produce concise evidence-backed notes. "
        "Do not invent facts, ground truth, scientific performance, dates, units, or causal conclusions. "
        "State missing evidence explicitly. Return plain text with factual statements and limitations.\n"
        f"Evidence: {json.dumps(evidence, sort_keys=True)}"
    )


def run_model_single_agent_instance(
    instance: dict[str, Any], project_root: str | Path, run_root: str | Path, backend: AgentBackend
) -> dict[str, Any]:
    """Run one real model-backed single-agent task and preserve its complete trace."""
    project_path = Path(project_root)
    instance_root = Path(run_root) / instance["instance_id"]
    artifacts_root = instance_root / "artifacts"
    artifacts_root.mkdir(parents=True, exist_ok=True)
    verification = evaluate_instance(instance, project_path)
    evidence = {
        "input_inventory": [inventory_path(path) for path in instance["input_files"]],
        "automated_check": verification["automated_check"],
    }
    prompt = _model_prompt(
        instance,
        "single analyst",
        evidence,
        "Synthesize the task answer and cite the supplied source paths in your notes.",
    )
    response = backend.run(AgentRequest(task_id=instance["instance_id"], prompt=prompt, evidence={"source_paths": [item["path"] for item in evidence["input_inventory"]]}))
    output = {
        "instance_id": instance["instance_id"],
        "role": "single_agent",
        "mode": "model_backed",
        "backend": response.backend,
        "response_text": response.text,
        "evidence_references": response.evidence_references,
        "usage": response.usage,
        "verification": verification["automated_check"],
        "claims": [],
        "assumptions": [],
        "review_status": "pending",
        "ground_truth_status": "pending",
        "scientific_claims_approved": False,
    }
    (artifacts_root / "single_agent.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    trace = [
        {"event": "model_single_agent_started", "role": "single_agent", "backend": response.backend, "timestamp": datetime.now(timezone.utc).isoformat()},
        {"event": "model_response_received", "timestamp": datetime.now(timezone.utc).isoformat(), "usage": response.usage},
        {"event": "verification_completed", "timestamp": datetime.now(timezone.utc).isoformat(), "valid": verification["automated_check"]["valid"]},
        {"event": "human_review_pending", "timestamp": datetime.now(timezone.utc).isoformat()},
    ]
    (instance_root / "single_agent_trace.jsonl").write_text("\n".join(json.dumps(entry) for entry in trace) + "\n", encoding="utf-8")
    return {"instance_id": instance["instance_id"], "task_id": instance["task_id"], "verification_valid": verification["automated_check"]["valid"], "backend": response.backend, "usage": response.usage, "review_status": "pending", "ground_truth_status": "pending"}


def run_model_coordinated_instance(
    instance: dict[str, Any], project_root: str | Path, run_root: str | Path, backend: AgentBackend
) -> dict[str, Any]:
    """Run model-backed role calls sequentially and preserve each role's output."""
    project_path = Path(project_root)
    instance_root = Path(run_root) / instance["instance_id"]
    artifacts_root = instance_root / "artifacts"
    artifacts_root.mkdir(parents=True, exist_ok=True)
    verification = evaluate_instance(instance, project_path)
    roles = ROLE_BY_TASK[instance["task_id"]]
    source_paths = [str(path) for path in instance["input_files"]]
    trace: list[dict[str, Any]] = []
    responses = []
    for role in roles:
        trace.append({"event": "model_role_started", "role": role, "timestamp": datetime.now(timezone.utc).isoformat()})
        evidence = {"input_paths": source_paths, "automated_check": verification["automated_check"], "role": role}
        response = backend.run(AgentRequest(task_id=f"{instance['instance_id']}:{role}", prompt=_model_prompt(instance, role, evidence, "Perform only your assigned evidence-review role; do not defer to hidden tools."), evidence={"source_paths": source_paths}))
        role_output = {
            "instance_id": instance["instance_id"], "role": role, "mode": "model_backed", "backend": response.backend,
            "response_text": response.text, "evidence_references": response.evidence_references, "usage": response.usage,
            "claims": [], "assumptions": [], "review_status": "pending", "ground_truth_status": "pending",
        }
        (artifacts_root / f"{role}.json").write_text(json.dumps(role_output, indent=2) + "\n", encoding="utf-8")
        responses.append(response)
        trace.append({"event": "model_role_completed", "role": role, "timestamp": datetime.now(timezone.utc).isoformat(), "usage": response.usage})
    trace.append({"event": "verification_completed", "timestamp": datetime.now(timezone.utc).isoformat(), "valid": verification["automated_check"]["valid"]})
    trace.append({"event": "human_review_pending", "timestamp": datetime.now(timezone.utc).isoformat()})
    (instance_root / "agent_trace.jsonl").write_text("\n".join(json.dumps(entry) for entry in trace) + "\n", encoding="utf-8")
    return {"instance_id": instance["instance_id"], "task_id": instance["task_id"], "roles": roles, "verification_valid": verification["automated_check"]["valid"], "backend": responses[0].backend if responses else None, "request_count": len(responses), "review_status": "pending", "ground_truth_status": "pending"}
