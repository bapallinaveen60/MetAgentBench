"""Task-specific automated checks for the five-instance pilot."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from metagentbench.runner import inventory_path


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def check_dataset_discovery(instance: dict[str, Any], project_root: Path) -> dict[str, Any]:
    inventory = [inventory_path(path) for path in instance["input_files"]]
    return {
        "check": "dataset_discovery",
        "valid": all(item["exists"] for item in inventory),
        "evidence": {"inputs": inventory},
        "issues": [item["path"] for item in inventory if not item["exists"]],
    }


def check_preprocessing(instance: dict[str, Any], project_root: Path) -> dict[str, Any]:
    label_audit = load_json(project_root / "data" / "catalog" / "label_audit.json")
    input_validation = load_json(project_root / "data" / "catalog" / "input_validation.json")
    valid = (
        label_audit["valid"]
        and input_validation["corrected_manifest"]["valid"]
        and input_validation["paired_npz"]["valid"]
    )
    return {
        "check": "preprocessing",
        "valid": valid,
        "evidence": {
            "label_values": {"train": label_audit["train"]["unique_values"], "test": label_audit["test"]["unique_values"]},
            "ignored_value": label_audit["ignore_value"],
            "manifest_rows": input_validation["corrected_manifest"]["row_count"],
            "manifest_splits": input_validation["corrected_manifest"]["split_counts"],
        },
        "issues": label_audit.get("errors", []) + input_validation["paired_npz"].get("errors", []),
    }


def check_data_fusion(instance: dict[str, Any], project_root: Path) -> dict[str, Any]:
    input_validation = load_json(project_root / "data" / "catalog" / "input_validation.json")
    input_baseline = load_json(project_root / "data" / "catalog" / "input_baseline.json")
    paired = input_validation["paired_npz"]
    valid = input_validation["valid"] and set(input_baseline["models"]) == {"A", "B"}
    return {
        "check": "data_fusion",
        "valid": valid,
        "evidence": {
            "scene_overlap": paired["scene_overlap"],
            "patch_overlap": paired["patch_overlap"],
            "model_representations": sorted(input_baseline["models"]),
            "baseline_interpretation": input_baseline["interpretation"],
        },
        "issues": paired.get("errors", []),
    }


def check_scientific_analysis(instance: dict[str, Any], project_root: Path) -> dict[str, Any]:
    label_audit = load_json(project_root / "data" / "catalog" / "label_audit.json")
    majority_baseline = load_json(project_root / "data" / "catalog" / "majority_baseline.json")
    valid = label_audit["valid"] and set(majority_baseline["results"]) == {"fourclass", "stratconv", "rain"}
    return {
        "check": "scientific_analysis",
        "valid": valid,
        "evidence": {
            "class_distribution": label_audit["class_distribution_comparison"],
            "majority_baseline_tasks": sorted(majority_baseline["results"]),
            "interpretation": majority_baseline["interpretation"],
        },
        "issues": [],
    }


def check_scientific_verification(instance: dict[str, Any], project_root: Path) -> dict[str, Any]:
    dataset_config = yaml.safe_load((project_root / "configs" / "datasets.yaml").read_text(encoding="utf-8"))
    required_reports = [
        project_root / "data" / "catalog" / "dataset_audit.json",
        project_root / "data" / "catalog" / "input_validation.json",
        project_root / "data" / "catalog" / "label_audit.json",
        project_root / "data" / "catalog" / "majority_baseline.json",
        project_root / "data" / "catalog" / "input_baseline.json",
    ]
    required_provenance = dataset_config["evaluation_policy"]["required_provenance"]
    valid = all(path.exists() for path in required_reports) and bool(required_provenance)
    return {
        "check": "scientific_verification",
        "valid": valid,
        "evidence": {
            "required_reports": [str(path) for path in required_reports],
            "required_provenance_fields": required_provenance,
            "reports_present": all(path.exists() for path in required_reports),
        },
        "issues": [str(path) for path in required_reports if not path.exists()],
    }


CHECKERS = {
    "DD-01": check_dataset_discovery,
    "PP-02": check_preprocessing,
    "DF-01": check_data_fusion,
    "SA-02": check_scientific_analysis,
    "SV-03": check_scientific_verification,
}


def evaluate_instance(instance: dict[str, Any], project_root: str | Path) -> dict[str, Any]:
    """Evaluate one pilot instance and label its artifact as review-pending."""
    root = Path(project_root)
    checker = CHECKERS[instance["task_id"]]
    result = checker(instance, root)
    return {
        "instance_id": instance["instance_id"],
        "task_id": instance["task_id"],
        "reference_status": "candidate_pending_human_review",
        "automated_check": result,
        "ground_truth_status": "pending",
    }
