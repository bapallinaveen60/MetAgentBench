"""Diagnostic workflow-quality scoring for evidence-only pilot runs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


METRICS = (
    "artifact_completeness",
    "provenance_completeness",
    "evidence_quality",
    "reproducibility",
    "limitation_quality",
    "trace_completeness",
    "unsupported_claim_rate",
)


def _read_trace(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def score_evidence_run(instance: dict[str, Any], instance_root: str | Path, arm: str) -> dict[str, Any]:
    """Score contract-level evidence properties without judging scientific truth."""
    root = Path(instance_root)
    artifacts = sorted((root / "artifacts").glob("*.json")) if (root / "artifacts").exists() else []
    trace_path = root / ("single_agent_trace.jsonl" if arm == "single_agent" else "agent_trace.jsonl")
    trace = _read_trace(trace_path)
    artifact_payloads = [json.loads(path.read_text(encoding="utf-8")) for path in artifacts]
    claims = [claim for payload in artifact_payloads for claim in payload.get("claims", [])]
    assumptions = [assumption for payload in artifact_payloads for assumption in payload.get("assumptions", [])]
    verification_valid = all(payload.get("verification", {}).get("valid", True) for payload in artifact_payloads)
    required_count = len(instance.get("required_artifacts", []))
    artifact_count = len(artifacts)
    metrics = {
        # Evidence-only stubs do not produce the task's final deliverables.
        "artifact_completeness": 0.0 if required_count else float(bool(artifact_count)),
        "provenance_completeness": float(all(payload.get("input_inventory") or payload.get("evidence") for payload in artifact_payloads)),
        "evidence_quality": float(verification_valid and bool(artifacts)),
        "reproducibility": float(bool(trace) and bool(artifacts)),
        "limitation_quality": float(bool(assumptions)),
        "trace_completeness": float(bool(trace) and any(item.get("event", "").endswith("completed") for item in trace)),
        "unsupported_claim_rate": 0.0 if not claims else None,
    }
    return {
        "instance_id": instance["instance_id"],
        "task_id": instance["task_id"],
        "arm": arm,
        "score_status": "diagnostic_only_evidence_contract",
        "metrics": metrics,
        "artifact_file_count": artifact_count,
        "required_artifact_count": required_count,
        "claim_count": len(claims),
        "assumption_count": len(assumptions),
        "trace_event_count": len(trace),
        "scientific_validity_claimed": False,
    }
