"""Deterministic role-based coordinator for the pilot benchmark."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from metagentbench.pilot_checks import evaluate_instance
from metagentbench.model_runtime import AgentBackend, AgentRequest
from metagentbench.provenance import build_run_manifest, prompt_sha256
from metagentbench.runner import inventory_path


ROLE_BY_TASK = {
    "DD-01": ["coordinator", "data_steward", "verifier"],
    "DD-02": ["coordinator", "data_steward", "science_analyst", "verifier"],
    "DD-03": ["coordinator", "data_steward", "verifier"],
    "DD-04": ["coordinator", "data_steward", "verifier"],
    "DD-05": ["coordinator", "data_steward", "science_analyst", "verifier"],
    "PP-01": ["coordinator", "data_steward", "verifier"],
    "PP-02": ["coordinator", "data_steward", "processing_agent", "verifier"],
    "PP-03": ["coordinator", "data_steward", "processing_agent", "verifier"],
    "PP-04": ["coordinator", "data_steward", "processing_agent", "verifier"],
    "PP-05": ["coordinator", "data_steward", "processing_agent", "verifier"],
    "DF-01": ["coordinator", "processing_agent", "science_analyst", "verifier"],
    "DF-02": ["coordinator", "processing_agent", "science_analyst", "verifier"],
    "DF-03": ["coordinator", "processing_agent", "science_analyst", "verifier"],
    "DF-04": ["coordinator", "data_steward", "processing_agent", "verifier"],
    "DF-05": ["coordinator", "processing_agent", "science_analyst", "verifier"],
    "SA-01": ["coordinator", "science_analyst", "verifier"],
    "SA-02": ["coordinator", "science_analyst", "verifier"],
    "SA-03": ["coordinator", "science_analyst", "verifier"],
    "SA-04": ["coordinator", "data_steward", "science_analyst", "verifier"],
    "SA-05": ["coordinator", "science_analyst", "verifier"],
    "SV-01": ["coordinator", "processing_agent", "verifier"],
    "SV-02": ["coordinator", "data_steward", "processing_agent", "verifier"],
    "SV-03": ["coordinator", "data_steward", "verifier"],
    "SV-04": ["coordinator", "data_steward", "verifier"],
    "SV-05": ["coordinator", "science_analyst", "verifier"],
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


ROLE_INSTRUCTIONS = {
    "data_steward": "Inventory input paths, file formats, sizes, checksum or deferred-checksum status, and missing inputs.",
    "processing_agent": "Check preprocessing, mask/ignored-label handling, manifest fields, and transformation traceability.",
    "science_analyst": "Summarize observed evidence, class/input distributions, and descriptive bounds without causal or performance claims.",
    "coordinator": "Synthesize the specialist outputs into a cohesive task summary addressing the required deliverables, citing source paths, and summarizing unresolved limitations.",
    "verifier": "Verify the coordinator synthesis and specialist outputs against the supplied evidence, checking citations, limitations, and absence of unsupported claims.",
}


def _norm_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _repair_truncated_json(candidate: str) -> dict[str, Any] | None:
    """Recover complete top-level fields from a JSON object truncated near the token cap."""
    text = candidate.strip()
    if not text.startswith("{"):
        return None
    stack: list[str] = []
    in_string = False
    escape = False
    for ch in text:
        if escape:
            escape = False
            continue
        if ch == "\\" and in_string:
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch in "{[":
            stack.append("}" if ch == "{" else "]")
        elif ch in "}]" and stack:
            stack.pop()

    attempts: list[str] = []
    trimmed = text.rstrip()
    if in_string:
        if trimmed.endswith("\\"):
            trimmed = trimmed[:-1]
        attempts.append(trimmed + '"' + "".join(reversed(stack)))
    last_comma = text.rfind(",")
    if last_comma > 0:
        prefix = text[:last_comma].rstrip()
        p_stack: list[str] = []
        p_str = False
        p_esc = False
        for ch in prefix:
            if p_esc:
                p_esc = False
                continue
            if ch == "\\" and p_str:
                p_esc = True
                continue
            if ch == '"':
                p_str = not p_str
                continue
            if not p_str:
                if ch in "{[":
                    p_stack.append("}" if ch == "{" else "]")
                elif ch in "}]" and p_stack:
                    p_stack.pop()
        if not p_str:
            attempts.append(prefix + "".join(reversed(p_stack)))
    for attempt in attempts:
        try:
            parsed = json.loads(attempt)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def _extract_json_object(text: str) -> dict[str, Any] | None:
    stripped = text.strip()
    candidates = [stripped]
    fenced = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", stripped, flags=re.DOTALL | re.IGNORECASE)
    candidates.extend(fenced)
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start != -1 and end > start:
        candidates.append(stripped[start : end + 1])
    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed
    if start != -1:
        repaired = _repair_truncated_json(stripped[start:])
        if repaired is not None:
            return repaired
    return None


def _parse_markdown_sections(text: str, required_artifacts: list[str]) -> tuple[dict[str, Any], list[str]]:
    req_by_norm = {_norm_key(name): name for name in required_artifacts}
    deliverables: dict[str, Any] = {}
    assumptions: list[str] = []
    current_target: str | None = None
    buffer: list[str] = []

    def flush() -> None:
        nonlocal buffer
        body = "\n".join(buffer).strip()
        if not body or current_target is None:
            buffer = []
            return
        if current_target in req_by_norm:
            deliverables[req_by_norm[current_target]] = body
        elif current_target in {"assumptions", "limitations", "assumptions_and_limitations", "limitations_and_assumptions"}:
            for line in buffer:
                cleaned = re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", line).strip()
                if cleaned:
                    assumptions.append(cleaned)
        buffer = []

    for line in text.splitlines():
        heading_match = re.match(r"^\s*(?:#{1,4}\s+(.+?)|\*\*([^*]+?)\*\*\s*:?)\s*$", line)
        if heading_match:
            flush()
            raw_title = (heading_match.group(1) or heading_match.group(2) or "").strip()
            current_target = _norm_key(raw_title)
            continue
        label_match = re.match(r"^\s*([A-Za-z0-9_ ]{3,48}):\s*(.*)$", line)
        if label_match and _norm_key(label_match.group(1)) in (set(req_by_norm) | {"assumptions", "limitations"}):
            flush()
            current_target = _norm_key(label_match.group(1))
            if label_match.group(2).strip():
                buffer.append(label_match.group(2).strip())
            continue
        if current_target is not None:
            buffer.append(line)
    flush()
    return deliverables, assumptions


def parse_structured_response(text: str, required_artifacts: list[str] | None = None) -> dict[str, Any]:
    """Extract declared deliverable sections and explicit assumptions without inventing content."""
    req = list(required_artifacts or [])
    req_by_norm = {_norm_key(name): name for name in req}
    parsed_json = _extract_json_object(text)
    if parsed_json is not None:
        raw_deliv = parsed_json.get("deliverables")
        deliverables: dict[str, Any] = {}
        if isinstance(raw_deliv, dict):
            for key, value in raw_deliv.items():
                canonical = req_by_norm.get(_norm_key(str(key)))
                if canonical and value not in (None, "", [], {}):
                    deliverables[canonical] = value
        raw_assumptions = parsed_json.get("assumptions") or parsed_json.get("limitations") or []
        assumptions = [str(item).strip() for item in raw_assumptions if str(item).strip()] if isinstance(raw_assumptions, list) else []
        return {
            "deliverables": deliverables,
            "assumptions": assumptions,
            "parsed_format": "json",
        }

    deliverables_md, assumptions_md = _parse_markdown_sections(text, req)
    if deliverables_md or assumptions_md:
        return {
            "deliverables": deliverables_md,
            "assumptions": assumptions_md,
            "parsed_format": "markdown_sections",
        }
    return {"deliverables": {}, "assumptions": [], "parsed_format": "plain_text"}


def _write_deliverable_artifacts(
    artifacts_root: Path,
    instance: dict[str, Any],
    produced_by_role: str,
    deliverables: dict[str, Any],
    evidence_references: list[str],
    backend: str,
) -> list[str]:
    written: list[str] = []
    for name, content in deliverables.items():
        payload = {
            "instance_id": instance["instance_id"],
            "task_id": instance["task_id"],
            "artifact_name": name,
            "kind": "deliverable",
            "produced_by_role": produced_by_role,
            "backend": backend,
            "content": content,
            "evidence_references": evidence_references,
            "claims": [],
            "review_status": "pending",
            "ground_truth_status": "pending",
            "scientific_claims_approved": False,
        }
        (artifacts_root / f"{name}.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        written.append(name)
    return written


def _model_prompt(
    instance: dict[str, Any],
    role: str,
    evidence: dict[str, Any],
    instruction: str,
    expect_deliverables: bool = False,
) -> str:
    if expect_deliverables:
        format_hint = (
            'Keep the entire JSON under 240 tokens. Return a JSON object with keys: '
            '"summary" (1-2 concise sentences citing source filenames), '
            '"deliverables" (object keyed by required_artifacts names, 1 short sentence each), and '
            '"assumptions" (up to 3 brief strings stating deferred checksums, missing evidence, or limitations).'
        )
    else:
        format_hint = (
            'Keep the entire JSON under 220 tokens. Return a JSON object with keys: '
            '"summary" (1-2 concise sentences citing source filenames) and '
            '"assumptions" (up to 3 brief strings stating deferred checksums, missing evidence, or limitations).'
        )
    return (
        f"You are the {role} in MetAgentBench task {instance['instance_id']}. {instruction}\n"
        "Use only the supplied evidence and cite the supplied source paths or filenames. "
        "Do not invent facts, ground truth, scientific performance, dates, units, or causal conclusions. "
        "State specific missing evidence, deferred checksums, and limitations explicitly.\n"
        f"{format_hint}\n"
        f"Evidence: {json.dumps(evidence, sort_keys=True)}"
    )


def run_model_single_agent_instance(
    instance: dict[str, Any],
    project_root: str | Path,
    run_root: str | Path,
    backend: AgentBackend,
    runtime_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run one real model-backed single-agent task and preserve its complete trace."""
    project_path = Path(project_root)
    instance_root = Path(run_root) / instance["instance_id"]
    artifacts_root = instance_root / "artifacts"
    artifacts_root.mkdir(parents=True, exist_ok=True)
    verification = evaluate_instance(instance, project_path)
    required_artifacts = list(instance.get("required_artifacts", []))
    evidence = {
        "input_inventory": [inventory_path(path) for path in instance["input_files"]],
        "automated_check": verification["automated_check"],
        "required_artifacts": required_artifacts,
    }
    prompt = _model_prompt(
        instance,
        "single analyst",
        evidence,
        "Synthesize the task answer and cite the supplied source paths in your notes.",
        expect_deliverables=bool(required_artifacts),
    )
    response = backend.run(AgentRequest(task_id=instance["instance_id"], prompt=prompt, evidence={"source_paths": [item["path"] for item in evidence["input_inventory"]]}))
    parsed = parse_structured_response(response.text, required_artifacts)
    written_deliverables = _write_deliverable_artifacts(
        artifacts_root,
        instance,
        "single_agent",
        parsed["deliverables"],
        response.evidence_references,
        response.backend,
    )
    output = {
        "instance_id": instance["instance_id"],
        "role": "single_agent",
        "mode": "model_backed",
        "backend": response.backend,
        "response_text": response.text,
        "parsed_format": parsed["parsed_format"],
        "deliverables": parsed["deliverables"],
        "deliverable_files": written_deliverables,
        "evidence_references": response.evidence_references,
        "input_inventory": evidence["input_inventory"],
        "usage": response.usage,
        "verification": verification["automated_check"],
        "claims": [],
        "assumptions": parsed["assumptions"],
        "review_status": "pending",
        "ground_truth_status": "pending",
        "scientific_claims_approved": False,
    }
    (artifacts_root / "single_agent.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    manifest = build_run_manifest(
        instance=instance,
        arm="single_agent",
        input_inventory=evidence["input_inventory"],
        prompt_records=[{"role": "single_agent", "prompt_sha256": prompt_sha256(prompt), "backend": response.backend}],
        runtime_config=runtime_config,
    )
    (instance_root / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    trace = [
        {"event": "model_single_agent_started", "role": "single_agent", "backend": response.backend, "timestamp": datetime.now(timezone.utc).isoformat()},
        {"event": "model_response_received", "timestamp": datetime.now(timezone.utc).isoformat(), "usage": response.usage},
        {"event": "verification_completed", "timestamp": datetime.now(timezone.utc).isoformat(), "valid": verification["automated_check"]["valid"]},
        {"event": "human_review_pending", "timestamp": datetime.now(timezone.utc).isoformat()},
    ]
    (instance_root / "single_agent_trace.jsonl").write_text("\n".join(json.dumps(entry) for entry in trace) + "\n", encoding="utf-8")
    return {"instance_id": instance["instance_id"], "task_id": instance["task_id"], "verification_valid": verification["automated_check"]["valid"], "backend": response.backend, "usage": response.usage, "deliverable_count": len(written_deliverables), "assumption_count": len(parsed["assumptions"]), "review_status": "pending", "ground_truth_status": "pending"}


def _record_role_artifact(
    artifacts_root: Path,
    instance_id: str,
    role: str,
    response: Any,
    assumptions: list[str] | None = None,
    extra_fields: dict[str, Any] | None = None,
) -> None:
    role_output: dict[str, Any] = {
        "instance_id": instance_id,
        "role": role,
        "mode": "model_backed",
        "backend": response.backend,
        "response_text": response.text,
        "evidence_references": response.evidence_references,
        "usage": response.usage,
        "claims": [],
        "assumptions": list(assumptions or []),
        "review_status": "pending",
        "ground_truth_status": "pending",
        "scientific_claims_approved": False,
    }
    if extra_fields:
        role_output.update(extra_fields)
    (artifacts_root / f"{role}.json").write_text(json.dumps(role_output, indent=2) + "\n", encoding="utf-8")


def run_model_coordinated_instance(
    instance: dict[str, Any],
    project_root: str | Path,
    run_root: str | Path,
    backend: AgentBackend,
    runtime_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run specialist roles, coordinator synthesis, and verifier handoff sequentially."""
    project_path = Path(project_root)
    instance_root = Path(run_root) / instance["instance_id"]
    artifacts_root = instance_root / "artifacts"
    artifacts_root.mkdir(parents=True, exist_ok=True)
    verification = evaluate_instance(instance, project_path)
    roles = ROLE_BY_TASK[instance["task_id"]]
    required_artifacts = list(instance.get("required_artifacts", []))
    input_inventory = [inventory_path(path) for path in instance["input_files"]]
    source_paths = [item["path"] for item in input_inventory]
    specialist_roles = [role for role in roles if role not in {"coordinator", "verifier"}]

    trace: list[dict[str, Any]] = []
    responses = []
    prompt_records: list[dict[str, Any]] = []
    specialist_outputs: dict[str, dict[str, Any]] = {}
    written_deliverables: list[str] = []

    for role in specialist_roles:
        trace.append({"event": "model_role_started", "role": role, "timestamp": datetime.now(timezone.utc).isoformat()})
        evidence = {
            "input_inventory": input_inventory,
            "automated_check": verification["automated_check"],
            "role": role,
            "task_prompt": instance.get("prompt", instance["title"]),
        }
        role_prompt = _model_prompt(instance, role, evidence, ROLE_INSTRUCTIONS[role])
        response = backend.run(
            AgentRequest(
                task_id=f"{instance['instance_id']}:{role}",
                prompt=role_prompt,
                evidence={"source_paths": source_paths},
            )
        )
        role_parsed = parse_structured_response(response.text)
        _record_role_artifact(
            artifacts_root,
            instance["instance_id"],
            role,
            response,
            assumptions=role_parsed["assumptions"],
            extra_fields={"parsed_format": role_parsed["parsed_format"]},
        )
        responses.append(response)
        prompt_records.append({"role": role, "prompt_sha256": prompt_sha256(role_prompt), "backend": response.backend})
        specialist_outputs[role] = {
            "response_text": response.text,
            "evidence_references": response.evidence_references,
            "assumptions": role_parsed["assumptions"],
        }
        trace.append({"event": "model_role_completed", "role": role, "timestamp": datetime.now(timezone.utc).isoformat(), "usage": response.usage})

    coordinator_text = ""
    coordinator_deliverables: dict[str, Any] = {}
    if "coordinator" in roles:
        trace.append({"event": "model_role_started", "role": "coordinator", "timestamp": datetime.now(timezone.utc).isoformat()})
        coord_evidence = {
            "input_inventory": input_inventory,
            "automated_check": verification["automated_check"],
            "required_artifacts": required_artifacts,
            "specialist_outputs": specialist_outputs,
        }
        coord_prompt = _model_prompt(
            instance,
            "coordinator",
            coord_evidence,
            ROLE_INSTRUCTIONS["coordinator"],
            expect_deliverables=bool(required_artifacts),
        )
        coord_response = backend.run(
            AgentRequest(
                task_id=f"{instance['instance_id']}:coordinator",
                prompt=coord_prompt,
                evidence={"source_paths": source_paths},
            )
        )
        coordinator_text = coord_response.text
        coord_parsed = parse_structured_response(coord_response.text, required_artifacts)
        coordinator_deliverables = coord_parsed["deliverables"]
        written_deliverables = _write_deliverable_artifacts(
            artifacts_root,
            instance,
            "coordinator",
            coordinator_deliverables,
            coord_response.evidence_references,
            coord_response.backend,
        )
        _record_role_artifact(
            artifacts_root,
            instance["instance_id"],
            "coordinator",
            coord_response,
            assumptions=coord_parsed["assumptions"],
            extra_fields={
                "parsed_format": coord_parsed["parsed_format"],
                "deliverables": coordinator_deliverables,
                "deliverable_files": written_deliverables,
                "synthesized_from_roles": specialist_roles,
                "input_inventory": input_inventory,
                "verification": verification["automated_check"],
            },
        )
        responses.append(coord_response)
        prompt_records.append({"role": "coordinator", "prompt_sha256": prompt_sha256(coord_prompt), "backend": coord_response.backend})
        trace.append({"event": "model_role_completed", "role": "coordinator", "timestamp": datetime.now(timezone.utc).isoformat(), "usage": coord_response.usage})
        trace.append({"event": "coordinator_synthesis_completed", "role": "coordinator", "synthesized_from_roles": specialist_roles, "deliverable_count": len(written_deliverables), "timestamp": datetime.now(timezone.utc).isoformat()})

    if "verifier" in roles:
        handoff_roles = specialist_roles + (["coordinator"] if "coordinator" in roles else [])
        trace.append({"event": "model_role_started", "role": "verifier", "timestamp": datetime.now(timezone.utc).isoformat()})
        verifier_evidence = {
            "input_inventory": input_inventory,
            "automated_check": verification["automated_check"],
            "required_artifacts": required_artifacts,
            "produced_deliverables": sorted(coordinator_deliverables),
            "handoff_from_roles": handoff_roles,
            "coordinator_synthesis": coordinator_text,
            "specialist_outputs": {role: item["response_text"] for role, item in specialist_outputs.items()},
        }
        verifier_prompt = _model_prompt(instance, "verifier", verifier_evidence, ROLE_INSTRUCTIONS["verifier"])
        verifier_response = backend.run(
            AgentRequest(
                task_id=f"{instance['instance_id']}:verifier",
                prompt=verifier_prompt,
                evidence={"source_paths": source_paths},
            )
        )
        verifier_parsed = parse_structured_response(verifier_response.text)
        _record_role_artifact(
            artifacts_root,
            instance["instance_id"],
            "verifier",
            verifier_response,
            assumptions=verifier_parsed["assumptions"],
            extra_fields={
                "parsed_format": verifier_parsed["parsed_format"],
                "handoff_from_roles": handoff_roles,
                "verification": verification["automated_check"],
            },
        )
        responses.append(verifier_response)
        prompt_records.append({"role": "verifier", "prompt_sha256": prompt_sha256(verifier_prompt), "backend": verifier_response.backend})
        trace.append({"event": "model_role_completed", "role": "verifier", "timestamp": datetime.now(timezone.utc).isoformat(), "usage": verifier_response.usage})
        trace.append({"event": "verifier_handoff_completed", "role": "verifier", "handoff_from_roles": handoff_roles, "timestamp": datetime.now(timezone.utc).isoformat()})

    manifest = build_run_manifest(
        instance=instance,
        arm="multi_agent",
        input_inventory=input_inventory,
        prompt_records=prompt_records,
        runtime_config=runtime_config,
    )
    (instance_root / "run_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    trace.append({"event": "verification_completed", "timestamp": datetime.now(timezone.utc).isoformat(), "valid": verification["automated_check"]["valid"]})
    trace.append({"event": "human_review_pending", "timestamp": datetime.now(timezone.utc).isoformat()})
    (instance_root / "agent_trace.jsonl").write_text("\n".join(json.dumps(entry) for entry in trace) + "\n", encoding="utf-8")
    return {
        "instance_id": instance["instance_id"],
        "task_id": instance["task_id"],
        "roles": roles,
        "execution_order": specialist_roles + (["coordinator"] if "coordinator" in roles else []) + (["verifier"] if "verifier" in roles else []),
        "has_coordinator_synthesis": "coordinator" in roles,
        "has_verifier_handoff": "verifier" in roles,
        "verification_valid": verification["automated_check"]["valid"],
        "backend": responses[0].backend if responses else None,
        "request_count": len(responses),
        "deliverable_count": len(written_deliverables),
        "review_status": "pending",
        "ground_truth_status": "pending",
    }
