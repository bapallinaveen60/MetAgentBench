"""Reproducible execution contract for the benchmark pilot."""

from __future__ import annotations

import hashlib
import json
import mimetypes
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml


SMALL_FILE_LIMIT = 64 * 1024 * 1024


def load_pilot(path: str | Path) -> dict[str, Any]:
    """Load the pilot instance document."""
    with Path(path).open(encoding="utf-8") as stream:
        return yaml.safe_load(stream) or {}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inventory_path(path: str | Path) -> dict[str, Any]:
    """Record an input path without copying or modifying it."""
    input_path = Path(path)
    if not input_path.exists():
        return {"path": str(input_path), "exists": False}
    if input_path.is_file():
        size = input_path.stat().st_size
        result = {
            "path": str(input_path),
            "exists": True,
            "kind": "file",
            "bytes": size,
            "format": input_path.suffix.lower() or mimetypes.guess_type(input_path.name)[0],
        }
        if size <= SMALL_FILE_LIMIT:
            result["sha256"] = sha256_file(input_path)
        else:
            result["sha256"] = None
            result["checksum_status"] = "deferred_large_file"
        return result
    files = [candidate for candidate in input_path.rglob("*") if candidate.is_file()]
    return {
        "path": str(input_path),
        "exists": True,
        "kind": "directory",
        "file_count": len(files),
        "total_bytes": sum(candidate.stat().st_size for candidate in files),
        "extensions": sorted({candidate.suffix.lower() or "[none]" for candidate in files}),
        "checksum_status": "metadata_inventory_only",
    }


def run_instance(instance: dict[str, Any], run_root: str | Path) -> dict[str, Any]:
    """Create manifests, trace, and review placeholders for one pilot instance."""
    instance_root = Path(run_root) / instance["instance_id"]
    instance_root.mkdir(parents=True, exist_ok=True)
    started_at = datetime.now(timezone.utc).isoformat()
    input_inventory = [inventory_path(path) for path in instance["input_files"]]
    missing_inputs = [item["path"] for item in input_inventory if not item["exists"]]
    automated_checks = {
        "all_paths_exist": not missing_inputs,
        "file_format_inventory": all("kind" in item for item in input_inventory if item["exists"]),
        "source_identifier_capture": all(item.get("path") for item in input_inventory),
        "declared_checks_present": bool(instance.get("automated_checks")),
    }
    status = "blocked_missing_input" if missing_inputs else "ready_for_agent"
    run_record = {
        "run_version": "0.1",
        "instance_id": instance["instance_id"],
        "task_id": instance["task_id"],
        "title": instance["title"],
        "started_at": started_at,
        "status": status,
        "input_inventory": input_inventory,
        "declared_automated_checks": instance["automated_checks"],
        "automated_checks": automated_checks,
        "required_artifacts": instance["required_artifacts"],
        "review_checks": instance["review_checks"],
        "ground_truth_status": instance["ground_truth_status"],
    }
    (instance_root / "run.json").write_text(json.dumps(run_record, indent=2) + "\n", encoding="utf-8")
    trace = [
        {"event": "run_started", "timestamp": started_at, "instance_id": instance["instance_id"]},
        {"event": "inputs_inventoried", "timestamp": datetime.now(timezone.utc).isoformat(), "input_count": len(input_inventory)},
        {"event": "automated_checks_completed", "timestamp": datetime.now(timezone.utc).isoformat(), "checks": automated_checks},
        {"event": "human_review_pending", "timestamp": datetime.now(timezone.utc).isoformat(), "checks": instance["review_checks"]},
    ]
    (instance_root / "trace.jsonl").write_text("\n".join(json.dumps(entry) for entry in trace) + "\n", encoding="utf-8")
    review = {
        "status": "pending",
        "instance_id": instance["instance_id"],
        "review_checks": {check: None for check in instance["review_checks"]},
        "reference_artifacts": instance["reference_artifacts"],
        "reviewer": None,
        "notes": [],
    }
    (instance_root / "review.json").write_text(json.dumps(review, indent=2) + "\n", encoding="utf-8")
    return run_record
