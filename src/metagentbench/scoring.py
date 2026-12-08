"""Workflow-quality scoring and descriptive comparison reporting for MetAgentBench."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from metagentbench.agents import ROLE_BY_TASK


METRICS = (
    "artifact_completeness",
    "provenance_completeness",
    "evidence_quality",
    "reproducibility",
    "limitation_quality",
    "trace_completeness",
    "unsupported_claim_rate",
)

LIMITATION_NON_DISCLOSURES = (
    "missing evidence: none explicitly stated",
    "missing evidence: none",
    "no additional evidence or missing information is explicitly stated",
    "does not include any missing",
)

LIMITATION_MARKERS = (
    "limitation",
    "deferred",
    "unavailable",
    "cannot be confirmed",
    "cannot be verified",
    "limits the",
    "not provided",
    "not specified",
    "not explicitly listed",
    "does not provide information",
    "does not include the contents",
    "missing evidence includes",
    "missing evidence:",
    "no checksums",
    "no additional evidence is provided regarding",
    "no additional details",
)

DELIVERABLE_EXTENSIONS = (".json", ".md", ".csv", ".txt")


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_trace(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _normalize_path(path: str) -> str:
    return path.replace("\\", "/").rstrip("/").lower()


def _has_substantive_text_limitation(payload: dict[str, Any]) -> bool:
    text = str(payload.get("response_text", "")).lower()
    for phrase in LIMITATION_NON_DISCLOSURES:
        text = text.replace(phrase, "")
    return any(marker in text for marker in LIMITATION_MARKERS)


def _has_limitation_disclosure(payload: dict[str, Any]) -> bool:
    return bool(payload.get("assumptions")) or _has_substantive_text_limitation(payload)


def _count_delivered_required_artifacts(
    instance: dict[str, Any],
    artifacts_dir: Path,
    artifact_payloads: list[dict[str, Any]],
) -> int:
    required = instance.get("required_artifacts", [])
    if not required:
        return 0
    delivered_keys = {
        key
        for payload in artifact_payloads
        for key, value in (payload.get("deliverables") or {}).items()
        if value
    }
    matched = 0
    for name in required:
        if name in delivered_keys or any((artifacts_dir / f"{name}{ext}").exists() for ext in DELIVERABLE_EXTENSIONS):
            matched += 1
    return matched


def _collect_referenced_paths(artifact_payloads: list[dict[str, Any]]) -> set[str]:
    referenced: set[str] = set()
    for payload in artifact_payloads:
        for ref in payload.get("evidence_references", []):
            referenced.add(_normalize_path(str(ref)))
        for item in payload.get("input_inventory", []):
            if isinstance(item, dict) and item.get("path"):
                referenced.add(_normalize_path(str(item["path"])))
    return referenced


def _compute_text_citation_rate(instance: dict[str, Any], artifact_payloads: list[dict[str, Any]]) -> float:
    input_files = instance.get("input_files", [])
    if not input_files:
        return 1.0
    combined_text = "\n".join(str(payload.get("response_text", "")) for payload in artifact_payloads).lower()
    combined_posix = combined_text.replace("\\", "/")
    cited = 0
    for raw_path in input_files:
        norm = _normalize_path(str(raw_path))
        name = Path(str(raw_path)).name.lower()
        if (name and name in combined_text) or (norm and norm in combined_posix):
            cited += 1
    return round(cited / len(input_files), 4)


def _trace_completeness(
    arm: str,
    task_id: str,
    trace: list[dict[str, Any]],
    is_model_backed: bool,
    artifact_payloads: list[dict[str, Any]],
) -> float:
    if not trace:
        return 0.0
    events = [str(entry.get("event", "")) for entry in trace]
    if arm == "single_agent":
        checkpoints = [
            any(ev in {"single_agent_started", "model_single_agent_started"} for ev in events),
            any(ev == "verification_completed" for ev in events),
            any(ev in {"human_review_pending"} or ev.endswith("completed") for ev in events),
        ]
        if is_model_backed:
            checkpoints.append(any(ev == "model_response_received" for ev in events))
        return round(sum(checkpoints) / len(checkpoints), 4)

    expected_roles = ROLE_BY_TASK.get(task_id) or [str(p.get("role", "")) for p in artifact_payloads if p.get("role")]
    if not expected_roles:
        return float(any(ev.endswith("completed") for ev in events))
    started_roles = {
        str(entry.get("role"))
        for entry in trace
        if entry.get("event") in {"role_started", "model_role_started"} and entry.get("role")
    }
    completed_roles = {
        str(entry.get("role"))
        for entry in trace
        if entry.get("event") in {"role_completed", "model_role_completed"} and entry.get("role")
    }
    role_pairs_done = sum(1 for role in expected_roles if role in started_roles and role in completed_roles)
    has_verification = int(any(ev == "verification_completed" for ev in events))
    return round((role_pairs_done + has_verification) / (len(expected_roles) + 1), 4)


def _verification_status(artifact_payloads: list[dict[str, Any]], trace: list[dict[str, Any]]) -> tuple[bool, bool]:
    """Return (verification_present, verification_valid) across artifacts and trace."""
    verif_values: list[bool] = []
    for payload in artifact_payloads:
        verif = payload.get("verification")
        if isinstance(verif, dict) and "valid" in verif:
            verif_values.append(bool(verif["valid"]))
    for entry in trace:
        if entry.get("event") == "verification_completed" and "valid" in entry:
            verif_values.append(bool(entry["valid"]))
    if not verif_values:
        return False, False
    return True, all(verif_values)


def score_evidence_run(instance: dict[str, Any], instance_root: str | Path, arm: str) -> dict[str, Any]:
    """Score contract-level evidence properties without judging scientific truth."""
    root = Path(instance_root)
    artifacts = sorted((root / "artifacts").glob("*.json")) if (root / "artifacts").exists() else []
    trace_path = root / ("single_agent_trace.jsonl" if arm == "single_agent" else "agent_trace.jsonl")
    trace = _read_trace(trace_path)
    artifact_payloads = [_read_json(path) for path in artifacts]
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


def score_workflow_run(
    instance: dict[str, Any],
    instance_root: str | Path,
    arm: str,
    max_requests_budget: int | None = None,
) -> dict[str, Any]:
    """Score workflow quality and provenance properties for a model-backed or contract run.

    This evaluates structural workflow completeness, provenance, trace capture,
    and limitation disclosure without judging scientific truth or ground truth.
    """
    root = Path(instance_root)
    artifacts_dir = root / "artifacts"
    artifacts = sorted(artifacts_dir.glob("*.json")) if artifacts_dir.exists() else []
    trace_path = root / ("single_agent_trace.jsonl" if arm == "single_agent" else "agent_trace.jsonl")
    trace = _read_trace(trace_path)
    artifact_payloads = [_read_json(path) for path in artifacts]
    role_payloads = [payload for payload in artifact_payloads if payload.get("role")] or artifact_payloads

    is_model_backed = any(payload.get("mode") == "model_backed" for payload in role_payloads)
    claims = [claim for payload in artifact_payloads for claim in payload.get("claims", [])]
    assumptions = [assumption for payload in role_payloads for assumption in payload.get("assumptions", [])]

    required_count = len(instance.get("required_artifacts", []))
    delivered_required = _count_delivered_required_artifacts(instance, artifacts_dir, artifact_payloads)
    artifact_completeness = (
        round(delivered_required / required_count, 4) if required_count else float(bool(artifacts))
    )

    if arm == "single_agent":
        expected_roles = ["single_agent"]
    else:
        expected_roles = ROLE_BY_TASK.get(instance["task_id"], [])
    present_roles = {
        str(payload.get("role"))
        for payload in role_payloads
        if payload.get("role")
        and (not is_model_backed or bool(str(payload.get("response_text", "")).strip()))
    }
    role_artifact_completeness = (
        round(sum(1 for role in expected_roles if role in present_roles) / len(expected_roles), 4)
        if expected_roles
        else float(bool(role_payloads))
    )

    expected_inputs = {_normalize_path(str(p)) for p in instance.get("input_files", [])}
    referenced_inputs = _collect_referenced_paths(artifact_payloads)
    input_reference_coverage = (
        round(len(expected_inputs & referenced_inputs) / len(expected_inputs), 4)
        if expected_inputs
        else float(bool(referenced_inputs))
    )
    text_source_citation_rate = _compute_text_citation_rate(instance, role_payloads)
    artifacts_with_provenance = sum(
        1
        for payload in role_payloads
        if (payload.get("evidence_references") or payload.get("input_inventory") or payload.get("evidence"))
        and (not is_model_backed or bool(payload.get("backend")))
    )
    artifact_prov_rate = (artifacts_with_provenance / len(role_payloads)) if role_payloads else 0.0
    if is_model_backed:
        provenance_completeness = round(
            (input_reference_coverage + artifact_prov_rate + text_source_citation_rate) / 3.0,
            4,
        )
    else:
        provenance_completeness = round(artifact_prov_rate * input_reference_coverage, 4)

    has_coordinator_synthesis = (
        arm == "multi_agent"
        and (
            any((artifacts_dir / name).exists() for name in ("coordinator_synthesis.json", "synthesis.json"))
            or any(entry.get("event") in {"coordinator_synthesis_completed", "synthesis_completed"} for entry in trace)
            or any(bool(payload.get("synthesized_from_roles")) for payload in role_payloads)
        )
    )
    has_verifier_handoff = (
        arm == "multi_agent"
        and (
            any(entry.get("event") in {"verifier_handoff", "verifier_handoff_completed"} for entry in trace)
            or any(bool(payload.get("handoff_from_roles")) for payload in role_payloads)
        )
    )

    verification_present, verification_valid = _verification_status(role_payloads, trace)
    all_substantive = bool(role_payloads) and all(
        (not is_model_backed or (bool(str(payload.get("response_text", "")).strip()) and bool(payload.get("evidence_references"))))
        for payload in role_payloads
    )
    has_embedded_verification = any(isinstance(payload.get("verification"), dict) for payload in role_payloads)
    if is_model_backed:
        if arm == "single_agent":
            evidence_quality = round(
                (int(verification_present and verification_valid) + int(all_substantive) + int(has_embedded_verification)) / 3.0,
                4,
            )
        else:
            evidence_quality = round(
                (
                    int(verification_present and verification_valid)
                    + int(all_substantive)
                    + int(has_coordinator_synthesis)
                    + int(has_verifier_handoff)
                )
                / 4.0,
                4,
            )
    else:
        evidence_quality = float(verification_present and verification_valid and all_substantive)

    usage_recorded = all(
        isinstance(payload.get("usage"), dict)
        and payload["usage"].get("prompt_eval_count") is not None
        and payload["usage"].get("eval_count") is not None
        for payload in role_payloads
    )
    status_recorded = all(
        payload.get("review_status") is not None and payload.get("ground_truth_status") is not None
        for payload in artifact_payloads
    )
    metadata_complete = status_recorded and (
        not is_model_backed or (usage_recorded and all(bool(payload.get("backend")) for payload in role_payloads))
    )
    has_inventory_or_manifest = (root / "run.json").exists() or (root / "run_manifest.json").exists() or any(
        bool(payload.get("input_inventory"))
        or bool((payload.get("verification") or {}).get("evidence", {}).get("inputs"))
        for payload in role_payloads
    )
    reproducibility = round(
        (int(bool(trace)) + int(bool(role_payloads)) + int(metadata_complete) + int(has_inventory_or_manifest)) / 4.0,
        4,
    )

    substantive_text_disclosures = sum(1 for payload in role_payloads if _has_substantive_text_limitation(payload))
    structured_limitation_artifacts = sum(1 for payload in role_payloads if bool(payload.get("assumptions")))
    limitation_disclosures = sum(1 for payload in role_payloads if _has_limitation_disclosure(payload))
    if role_payloads:
        if is_model_backed:
            text_lim_rate = substantive_text_disclosures / len(role_payloads)
            struct_lim_rate = structured_limitation_artifacts / len(role_payloads)
            limitation_quality = round(0.8 * text_lim_rate + 0.2 * struct_lim_rate, 4)
        else:
            limitation_quality = float(bool(assumptions))
    else:
        limitation_quality = 0.0

    trace_completeness = _trace_completeness(arm, instance["task_id"], trace, is_model_backed, role_payloads)

    prompt_tokens = sum(int((payload.get("usage") or {}).get("prompt_eval_count") or 0) for payload in role_payloads)
    eval_tokens = sum(int((payload.get("usage") or {}).get("eval_count") or 0) for payload in role_payloads)
    response_chars = sum(len(str(payload.get("response_text", ""))) for payload in role_payloads)
    model_trace_events = [
        entry for entry in trace if entry.get("event") in {"model_response_received", "model_role_completed"}
    ]
    request_count = (len(model_trace_events) or len(role_payloads)) if is_model_backed else 0
    within_budget = (request_count <= max_requests_budget) if (max_requests_budget is not None and is_model_backed) else None

    backends = sorted({str(payload.get("backend")) for payload in role_payloads if payload.get("backend")})
    metrics = {
        "artifact_completeness": artifact_completeness,
        "provenance_completeness": provenance_completeness,
        "evidence_quality": evidence_quality,
        "reproducibility": reproducibility,
        "limitation_quality": limitation_quality,
        "trace_completeness": trace_completeness,
        "unsupported_claim_rate": 0.0 if not claims else None,
    }
    return {
        "instance_id": instance["instance_id"],
        "task_id": instance["task_id"],
        "arm": arm,
        "mode": "model_backed" if is_model_backed else "evidence_stub",
        "backend": backends[0] if len(backends) == 1 else (backends or None),
        "score_status": "workflow_quality_calibrated_descriptive_no_scientific_claims",
        "ground_truth_status": "pending",
        "scientific_validity_claimed": False,
        "metrics": metrics,
        "diagnostics": {
            "role_artifact_completeness": role_artifact_completeness,
            "delivered_required_artifact_count": delivered_required,
            "required_artifact_count": required_count,
            "artifact_file_count": len(artifacts),
            "expected_role_count": len(expected_roles),
            "input_reference_coverage": input_reference_coverage,
            "text_source_citation_rate": text_source_citation_rate,
            "limitation_disclosure_count": limitation_disclosures,
            "substantive_text_limitation_count": substantive_text_disclosures,
            "structured_assumption_count": len(assumptions),
            "has_inventory_or_manifest": has_inventory_or_manifest,
            "claim_count": len(claims),
            "trace_event_count": len(trace),
            "verification_valid": verification_valid if verification_present else None,
            "has_coordinator_synthesis": has_coordinator_synthesis,
            "has_verifier_handoff": has_verifier_handoff,
            "within_request_budget": within_budget,
        },
        "usage": {
            "request_count": request_count,
            "prompt_eval_count": prompt_tokens,
            "eval_count": eval_tokens,
            "total_tokens": prompt_tokens + eval_tokens,
            "response_chars": response_chars,
        },
    }


def _descriptive_stats(values: list[float]) -> dict[str, Any]:
    if not values:
        return {"count": 0, "mean": None, "min": None, "max": None}
    return {
        "count": len(values),
        "mean": round(sum(values) / len(values), 4),
        "min": round(min(values), 4),
        "max": round(max(values), 4),
    }


def summarize_arm_scores(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute descriptive arm-level summaries without inferential testing."""
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(row["arm"], []).append(row)

    summaries: dict[str, Any] = {}
    diagnostic_keys = (
        "role_artifact_completeness",
        "input_reference_coverage",
        "text_source_citation_rate",
    )
    for arm, arm_rows in grouped.items():
        metric_summary = {
            metric: _descriptive_stats([float(r["metrics"][metric]) for r in arm_rows if r["metrics"].get(metric) is not None])
            for metric in METRICS
        }
        diag_summary = {
            key: _descriptive_stats([float(r["diagnostics"][key]) for r in arm_rows if r["diagnostics"].get(key) is not None])
            for key in diagnostic_keys
        }
        total_requests = sum(int(r["usage"]["request_count"]) for r in arm_rows)
        total_prompt = sum(int(r["usage"]["prompt_eval_count"]) for r in arm_rows)
        total_eval = sum(int(r["usage"]["eval_count"]) for r in arm_rows)
        total_chars = sum(int(r["usage"]["response_chars"]) for r in arm_rows)
        n = len(arm_rows)
        summaries[arm] = {
            "task_count": n,
            "workflow_metrics": metric_summary,
            "diagnostics": {
                **diag_summary,
                "coordinator_synthesis_count": sum(1 for r in arm_rows if r["diagnostics"]["has_coordinator_synthesis"]),
                "verifier_handoff_count": sum(1 for r in arm_rows if r["diagnostics"]["has_verifier_handoff"]),
                "all_within_request_budget": all(r["diagnostics"]["within_request_budget"] is not False for r in arm_rows),
            },
            "compute_usage": {
                "total_requests": total_requests,
                "total_prompt_tokens": total_prompt,
                "total_eval_tokens": total_eval,
                "total_tokens": total_prompt + total_eval,
                "total_response_chars": total_chars,
                "mean_requests_per_task": round(total_requests / n, 4) if n else None,
                "mean_prompt_tokens_per_task": round(total_prompt / n, 4) if n else None,
                "mean_eval_tokens_per_task": round(total_eval / n, 4) if n else None,
                "mean_total_tokens_per_task": round((total_prompt + total_eval) / n, 4) if n else None,
                "mean_response_chars_per_task": round(total_chars / n, 4) if n else None,
            },
        }
    return summaries


def build_comparison_report(
    run_root: str | Path,
    pilot_path: str | Path,
    review_path: str | Path | None = None,
    protocol_path: str | Path | None = None,
) -> dict[str, Any]:
    """Score an approved model-backed comparison run and produce a descriptive report."""
    run_dir = Path(run_root)
    pilot = yaml.safe_load(Path(pilot_path).read_text(encoding="utf-8")) or {}
    instances = pilot.get("instances", [])

    budget_by_arm = {"single_agent": 1, "multi_agent": 5}
    if protocol_path and Path(protocol_path).exists():
        protocol = yaml.safe_load(Path(protocol_path).read_text(encoding="utf-8")) or {}
        compute = protocol.get("reporting", {}).get("compute_budget", {})
        budget_by_arm["single_agent"] = int(compute.get("single_agent_max_requests_per_task", 1))
        budget_by_arm["multi_agent"] = int(compute.get("multi_agent_max_requests_per_task", 5))

    review_record = _read_json(Path(review_path)) if review_path and Path(review_path).exists() else None
    summary_path = run_dir / "comparison_summary.json"
    run_summary = _read_json(summary_path) if summary_path.exists() else {}

    rows: list[dict[str, Any]] = []
    for instance in instances:
        inst_id = instance["instance_id"]
        for arm in ("single_agent", "multi_agent"):
            inst_dir = run_dir / arm / inst_id
            if inst_dir.exists():
                rows.append(score_workflow_run(instance, inst_dir, arm, max_requests_budget=budget_by_arm[arm]))

    arm_summaries = summarize_arm_scores(rows)
    multi_summary = arm_summaries.get("multi_agent", {})
    single_summary = arm_summaries.get("single_agent", {})
    multi_diag = multi_summary.get("diagnostics", {})

    synth_count = multi_diag.get("coordinator_synthesis_count", 0)
    handoff_count = multi_diag.get("verifier_handoff_count", 0)
    if synth_count == len(instances) and handoff_count == len(instances) and instances:
        coord_finding = (
            f"Multi-agent coordinator synthesis count is {synth_count}/{len(instances)} "
            f"and verifier handoff count is {handoff_count}/{len(instances)}: "
            "specialist outputs were passed to coordinator synthesis and then to verifier handoff."
        )
    else:
        coord_finding = (
            f"Multi-agent coordinator synthesis count is {synth_count}/{len(instances)} "
            f"and verifier handoff count is {handoff_count}/{len(instances)}: "
            "role calls executed sequentially over identical automated-check evidence without passing "
            "specialist outputs to a coordinator synthesis step or a verifier handoff."
        )

    single_art_mean = (single_summary.get("workflow_metrics", {}).get("artifact_completeness") or {}).get("mean")
    multi_art_mean = (multi_summary.get("workflow_metrics", {}).get("artifact_completeness") or {}).get("mean")
    single_role_mean = (single_summary.get("diagnostics", {}).get("role_artifact_completeness") or {}).get("mean")
    multi_role_mean = (multi_diag.get("role_artifact_completeness") or {}).get("mean")
    if single_art_mean == 0.0 and multi_art_mean == 0.0:
        deliverable_finding = (
            "Both arms scored 0.0 on deliverable artifact_completeness because neither arm emitted the "
            f"named task deliverables; role_artifact_completeness averaged {single_role_mean} vs {multi_role_mean}."
        )
    else:
        deliverable_finding = (
            f"Deliverable artifact_completeness averaged {single_art_mean} for single_agent versus "
            f"{multi_art_mean} for multi_agent (role_artifact_completeness: {single_role_mean} vs {multi_role_mean})."
        )

    total_claims = sum(int(r["diagnostics"].get("claim_count", 0)) for r in rows)
    total_assumptions = sum(int(r["diagnostics"].get("structured_assumption_count", 0)) for r in rows)
    if total_assumptions == 0:
        assumptions_finding = (
            f"All role outputs preserve claims_count={total_claims} and structured_assumption_count=0; "
            "limitation disclosures were expressed in plain-text response_text rather than structured assumptions lists."
        )
    else:
        assumptions_finding = (
            f"Outputs preserve claims_count={total_claims} across all scored rows and capture "
            f"{total_assumptions} structured assumptions across role artifacts."
        )

    findings = [
        deliverable_finding,
        coord_finding,
        (
            f"In-text source citation rate averaged {single_summary.get('diagnostics', {}).get('text_source_citation_rate', {}).get('mean')} "
            f"for single_agent versus {multi_diag.get('text_source_citation_rate', {}).get('mean')} for multi_agent."
        ),
        assumptions_finding,
    ]

    return {
        "run_id": run_dir.name,
        "run_root": str(run_dir),
        "pilot_version": pilot.get("pilot_version"),
        "instance_count": len(instances),
        "scored_row_count": len(rows),
        "source_comparison_status": run_summary.get("comparison_status"),
        "review_approval": {
            "status": review_record.get("status") if review_record else "not_recorded",
            "reviewer": review_record.get("reviewer") if review_record else None,
            "reviewed_at": review_record.get("reviewed_at") if review_record else None,
            "scientific_experiment_claimed": review_record.get("scientific_experiment_claimed", False) if review_record else False,
        },
        "report_status": "descriptive_pilot_comparison_no_scientific_claims",
        "ground_truth_status": "pending",
        "scientific_validity_claimed": False,
        "inferential_testing_enabled": False,
        "safeguards": {
            "no_ground_truth_promotion": True,
            "no_scientific_claims": True,
            "no_inferential_claims_on_pilot": True,
            "ignored_label_policy": "-99 is the declared ignored label; presence in both splits is not leakage",
            "paired_inputs_policy": "x_A and x_B are paired input representations, not model outputs",
        },
        "arms": arm_summaries,
        "architectural_findings": findings,
        "rows": rows,
    }


def _fmt_stat(stat: dict[str, Any] | None) -> str:
    if not stat or stat.get("mean") is None:
        return "n/a"
    return f"{stat['mean']:.3f} ({stat['min']:.3f}..{stat['max']:.3f})"


def render_comparison_report_markdown(report: dict[str, Any]) -> str:
    """Render a descriptive or inferential Markdown comparison report with safeguards preserved."""
    single = report["arms"].get("single_agent", {})
    multi = report["arms"].get("multi_agent", {})
    approval = report["review_approval"]
    inferential = report.get("inferential_comparison") or {}
    is_full_study = bool(report.get("inferential_testing_enabled") and inferential.get("inferential_testing_enabled"))
    title = "# Full 25-task study comparison report" if is_full_study else "# Model-backed pilot comparison report"
    safeguard_banner = (
        "> **Safeguards:** Workflow-quality comparison with paired bootstrap CIs and Holm-Bonferroni correction "
        "enabled across 25 reviewed study instances. `ground_truth_status` remains `pending` and "
        "`scientific_validity_claimed` is `false`; do not treat workflow metrics as evidence of scientific truth."
        if is_full_study
        else "> **Safeguards:** Descriptive workflow-quality report only. `ground_truth_status` remains `pending`, "
        "`scientific_validity_claimed` is `false`, and inferential testing (bootstrap CIs and Holm-Bonferroni "
        "correction) is disabled for the five-task pilot. Do not treat pilot metrics as evidence of scientific "
        "performance or multi-agent superiority."
    )
    instance_label = "Study instances scored" if is_full_study else "Pilot instances scored"
    lines = [
        title,
        "",
        safeguard_banner,
        "",
        "## Run and approval metadata",
        "",
        f"- Run ID: `{report['run_id']}`",
        f"- Report status: `{report['report_status']}`",
        f"- Human review status: `{approval['status']}` ({approval['reviewer'] or 'unassigned'}, {approval['reviewed_at'] or 'n/a'})",
        f"- {instance_label}: {report['instance_count']} ({report['scored_row_count']} arm-task rows)",
        f"- Ground truth status: `{report['ground_truth_status']}`",
        f"- Inferential testing enabled: `{report['inferential_testing_enabled']}`",
        "",
        "## Arm-level descriptive workflow metrics",
        "",
        "| Metric | single_agent mean (min..max) | multi_agent mean (min..max) |",
        "| --- | --- | --- |",
    ]
    for metric in METRICS:
        s_stat = single.get("workflow_metrics", {}).get(metric)
        m_stat = multi.get("workflow_metrics", {}).get(metric)
        lines.append(f"| `{metric}` | {_fmt_stat(s_stat)} | {_fmt_stat(m_stat)} |")

    s_diag = single.get("diagnostics", {})
    m_diag = multi.get("diagnostics", {})
    lines.extend([
        f"| `role_artifact_completeness` (diagnostic) | {_fmt_stat(s_diag.get('role_artifact_completeness'))} | {_fmt_stat(m_diag.get('role_artifact_completeness'))} |",
        f"| `text_source_citation_rate` (diagnostic) | {_fmt_stat(s_diag.get('text_source_citation_rate'))} | {_fmt_stat(m_diag.get('text_source_citation_rate'))} |",
        "",
        "## Compute and token usage summary",
        "",
        "| Summary field | single_agent | multi_agent |",
        "| --- | --- | --- |",
    ])
    s_use = single.get("compute_usage", {})
    m_use = multi.get("compute_usage", {})
    usage_rows = [
        ("Total model requests", "total_requests"),
        ("Mean requests / task", "mean_requests_per_task"),
        ("Total prompt tokens", "total_prompt_tokens"),
        ("Total generated tokens", "total_eval_tokens"),
        ("Total tokens", "total_tokens"),
        ("Mean total tokens / task", "mean_total_tokens_per_task"),
        ("Total response chars", "total_response_chars"),
        ("Mean response chars / task", "mean_response_chars_per_task"),
    ]
    for label, key in usage_rows:
        lines.append(f"| {label} | {s_use.get(key)} | {m_use.get(key)} |")

    lines.extend([
        "",
        "## Per-instance scored rows",
        "",
        "| Instance | Arm | Requests | Tokens (prompt/eval) | Artifact | Provenance | Evidence | Repro | Limitation | Trace | Citation rate |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for row in report["rows"]:
        m = row["metrics"]
        u = row["usage"]
        d = row["diagnostics"]
        lines.append(
            f"| `{row['instance_id']}` | `{row['arm']}` | {u['request_count']} | "
            f"{u['prompt_eval_count']}/{u['eval_count']} | "
            f"{m['artifact_completeness']:.2f} | {m['provenance_completeness']:.2f} | "
            f"{m['evidence_quality']:.2f} | {m['reproducibility']:.2f} | "
            f"{m['limitation_quality']:.2f} | {m['trace_completeness']:.2f} | "
            f"{d['text_source_citation_rate']:.2f} |"
        )

    lines.extend([
        "",
        "## Coordination inspection and workflow gaps",
        "",
    ])
    for finding in report["architectural_findings"]:
        lines.append(f"- {finding}")

    inferential = report.get("inferential_comparison") or {}
    if inferential.get("inferential_testing_enabled") and inferential.get("comparisons"):
        lines.extend([
            "",
            "## Inferential comparison (paired bootstrap & Holm-Bonferroni)",
            "",
            f"- Paired instances: {inferential['paired_instance_count']} (resamples={inferential['resamples']}, seed={inferential['seed']}, alpha={inferential['alpha']})",
            "",
            "| Metric | Mean diff (B - A) | 95% Bootstrap CI | Unadjusted p | Holm adjusted p | Significant |",
            "| --- | ---: | --- | ---: | ---: | --- |",
        ])
        for metric, comp in inferential["comparisons"].items():
            ci = comp["ci_percentile_95"]
            lines.append(
                f"| `{metric}` | {comp['mean_diff_b_minus_a']:.4f} | "
                f"[{ci[0]:.4f}, {ci[1]:.4f}] | {comp['unadjusted_p']:.6f} | "
                f"{comp['holm_adjusted_p']:.6f} | `{comp['significant_at_alpha']}` |"
            )

    lines.extend([
        "",
        "## Safeguards and next gates",
        "",
        "- `ground_truth_status` remains `pending`; neither arm's outputs are benchmark ground truth.",
        "- `-99` is the declared ignored label; its presence in both splits is expected masking, not leakage.",
        "- `x_A` and `x_B` are paired input representations, not model outputs.",
        "- Full 25-task controlled comparison and bootstrap/Holm inferential testing remain gated on independently reviewed reference artifacts and leakage/transformation verification.",
        "",
    ])
    return "\n".join(lines)
