"""Replayability and provenance validation for MetAgentBench runs."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from metagentbench.runner import sha256_file


REQUIRED_PROVENANCE_FIELDS = (
    "absolute_source_path",
    "relative_file_identifier",
    "checksum",
    "product_metadata",
    "transformation_log",
)


def _normalize_path(path: str) -> str:
    return path.replace("\\", "/").rstrip("/").lower()


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_trace(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def prompt_sha256(prompt: str) -> str:
    """Return SHA-256 digest of a model prompt for replay provenance."""
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


def build_run_manifest(
    instance: dict[str, Any],
    arm: str,
    input_inventory: list[dict[str, Any]],
    prompt_records: list[dict[str, Any]],
    runtime_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a replayable manifest linking inputs, checksums, and prompt digests."""
    return {
        "manifest_version": "0.1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "instance_id": instance["instance_id"],
        "task_id": instance["task_id"],
        "arm": arm,
        "ground_truth_status": instance.get("ground_truth_status", "pending"),
        "required_provenance_fields": list(REQUIRED_PROVENANCE_FIELDS),
        "input_inventory": input_inventory,
        "prompt_records": prompt_records,
        "runtime_config": runtime_config or {},
    }


def _collect_inventory_by_path(
    instance_root: Path,
    artifact_payloads: list[dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], bool]:
    inventory_by_path: dict[str, dict[str, Any]] = {}
    manifest_path = instance_root / "run_manifest.json"
    has_manifest = manifest_path.exists()
    if has_manifest:
        manifest = _read_json(manifest_path)
        for item in manifest.get("input_inventory", []):
            if isinstance(item, dict) and item.get("path"):
                inventory_by_path[_normalize_path(str(item["path"]))] = item
    for payload in artifact_payloads:
        for item in payload.get("input_inventory", []):
            if isinstance(item, dict) and item.get("path"):
                inventory_by_path.setdefault(_normalize_path(str(item["path"])), item)
        verif_inputs = (payload.get("verification") or {}).get("evidence", {}).get("inputs", [])
        for item in verif_inputs:
            if isinstance(item, dict) and item.get("path"):
                inventory_by_path.setdefault(_normalize_path(str(item["path"])), item)
    return inventory_by_path, has_manifest


def _check_timestamps_monotonic(trace: list[dict[str, Any]]) -> bool:
    timestamps = [entry.get("timestamp") for entry in trace if entry.get("timestamp")]
    if len(timestamps) != len(trace) or not timestamps:
        return False
    parsed = [datetime.fromisoformat(str(ts)) for ts in timestamps]
    return all(parsed[idx] <= parsed[idx + 1] for idx in range(len(parsed) - 1))


def validate_instance_provenance(
    instance: dict[str, Any],
    instance_root: str | Path,
    arm: str,
    verify_small_file_hashes: bool = True,
) -> dict[str, Any]:
    """Validate provenance completeness and replay readiness for one arm-instance run."""
    root = Path(instance_root)
    artifacts_dir = root / "artifacts"
    artifacts = sorted(artifacts_dir.glob("*.json")) if artifacts_dir.exists() else []
    artifact_payloads = [_read_json(path) for path in artifacts]
    role_payloads = [payload for payload in artifact_payloads if payload.get("role")] or artifact_payloads
    trace_path = root / ("single_agent_trace.jsonl" if arm == "single_agent" else "agent_trace.jsonl")
    trace = _read_trace(trace_path)

    inventory_by_path, has_run_manifest = _collect_inventory_by_path(root, artifact_payloads)
    referenced_paths = {
        _normalize_path(str(ref))
        for payload in artifact_payloads
        for ref in payload.get("evidence_references", [])
    } | set(inventory_by_path)

    input_checks: list[dict[str, Any]] = []
    hash_mismatches: list[str] = []
    for raw_path in instance.get("input_files", []):
        norm = _normalize_path(str(raw_path))
        inv = inventory_by_path.get(norm, {})
        has_abs = norm in referenced_paths
        has_rel = bool(Path(str(raw_path)).name)
        sha_val = inv.get("sha256")
        checksum_status = inv.get("checksum_status")
        has_checksum_or_status = bool(sha_val) or checksum_status in {"deferred_large_file", "metadata_inventory_only"}
        hash_verified: bool | None = None
        if verify_small_file_hashes and sha_val and Path(str(raw_path)).is_file():
            actual = sha256_file(Path(str(raw_path)))
            hash_verified = actual == sha_val
            if not hash_verified:
                hash_mismatches.append(str(raw_path))
        has_product_meta = bool(inv.get("kind")) and (
            inv.get("bytes") is not None or inv.get("file_count") is not None
        )
        input_checks.append(
            {
                "path": str(raw_path),
                "relative_file_identifier": Path(str(raw_path)).name,
                "absolute_source_path": has_abs,
                "checksum_or_deferred_recorded": has_checksum_or_status,
                "hash_verified": hash_verified,
                "product_metadata_recorded": has_product_meta,
            }
        )

    trace_monotonic = _check_timestamps_monotonic(trace)
    has_transformation_log = bool(trace) and trace_monotonic and any(
        entry.get("event") == "verification_completed" for entry in trace
    )
    backends_recorded = bool(role_payloads) and all(bool(p.get("backend")) for p in role_payloads)
    usage_recorded = bool(role_payloads) and all(
        isinstance(p.get("usage"), dict)
        and p["usage"].get("prompt_eval_count") is not None
        and p["usage"].get("eval_count") is not None
        for p in role_payloads
    )

    all_inputs_provenance_ok = all(
        item["absolute_source_path"] and item["checksum_or_deferred_recorded"] and item["product_metadata_recorded"]
        for item in input_checks
    )
    provenance_valid = all_inputs_provenance_ok and has_transformation_log and not hash_mismatches
    replayable = provenance_valid and backends_recorded and usage_recorded and has_run_manifest

    return {
        "instance_id": instance["instance_id"],
        "task_id": instance["task_id"],
        "arm": arm,
        "provenance_valid": provenance_valid,
        "fully_replayable": replayable,
        "checks": {
            "all_absolute_paths_present": all(item["absolute_source_path"] for item in input_checks),
            "all_checksums_or_deferred_present": all(item["checksum_or_deferred_recorded"] for item in input_checks),
            "all_product_metadata_present": all(item["product_metadata_recorded"] for item in input_checks),
            "small_file_hash_mismatches": hash_mismatches,
            "transformation_log_valid": has_transformation_log,
            "trace_timestamps_monotonic": trace_monotonic,
            "backends_recorded": backends_recorded,
            "usage_recorded": usage_recorded,
            "has_run_manifest": has_run_manifest,
        },
        "input_checks": input_checks,
    }


def validate_run_provenance(
    run_root: str | Path,
    pilot_path: str | Path,
    datasets_config_path: str | Path | None = None,
    verify_small_file_hashes: bool = True,
) -> dict[str, Any]:
    """Validate provenance and replay readiness across all rows in a comparison run."""
    run_dir = Path(run_root)
    pilot = yaml.safe_load(Path(pilot_path).read_text(encoding="utf-8")) or {}
    instances = pilot.get("instances", [])

    declared_required = list(REQUIRED_PROVENANCE_FIELDS)
    if datasets_config_path and Path(datasets_config_path).exists():
        ds_cfg = yaml.safe_load(Path(datasets_config_path).read_text(encoding="utf-8")) or {}
        declared_required = list(ds_cfg.get("evaluation_policy", {}).get("required_provenance", REQUIRED_PROVENANCE_FIELDS))

    rows: list[dict[str, Any]] = []
    for instance in instances:
        inst_id = instance["instance_id"]
        for arm in ("single_agent", "multi_agent"):
            inst_dir = run_dir / arm / inst_id
            if inst_dir.exists():
                rows.append(
                    validate_instance_provenance(
                        instance,
                        inst_dir,
                        arm,
                        verify_small_file_hashes=verify_small_file_hashes,
                    )
                )

    provenance_passed = sum(1 for row in rows if row["provenance_valid"])
    fully_replayable = sum(1 for row in rows if row["fully_replayable"])
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "run_id": run_dir.name,
        "run_root": str(run_dir),
        "required_provenance_fields": declared_required,
        "row_count": len(rows),
        "provenance_valid_count": provenance_passed,
        "fully_replayable_count": fully_replayable,
        "all_provenance_valid": bool(rows) and provenance_passed == len(rows),
        "all_fully_replayable": bool(rows) and fully_replayable == len(rows),
        "ground_truth_status": "pending",
        "rows": rows,
    }
