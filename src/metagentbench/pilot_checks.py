"""Task-specific automated checks across the 5-task pilot and 25-task study."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from metagentbench.runner import inventory_path


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _paths_evidence(instance: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    inventory = [inventory_path(path) for path in instance.get("input_files", [])]
    missing = [item["path"] for item in inventory if not item["exists"]]
    return inventory, missing


def check_dataset_discovery(instance: dict[str, Any], project_root: Path) -> dict[str, Any]:
    inventory, missing = _paths_evidence(instance)
    return {
        "check": "dataset_discovery",
        "valid": not missing,
        "evidence": {"inputs": inventory},
        "issues": missing,
    }


def check_dataset_semantics_and_scope(instance: dict[str, Any], project_root: Path) -> dict[str, Any]:
    inventory, missing = _paths_evidence(instance)
    ds_cfg = yaml.safe_load((project_root / "configs" / "datasets.yaml").read_text(encoding="utf-8"))
    policy = ds_cfg.get("evaluation_policy", {})
    valid = not missing and bool(ds_cfg.get("sources")) and bool(ds_cfg.get("label_semantics"))
    evidence: dict[str, Any] = {
        "inputs": inventory,
        "source_ids": [src["source_id"] for src in ds_cfg.get("sources", [])],
        "geographic_scope": policy.get("geographic_scope"),
        "temporal_windows": policy.get("temporal_windows"),
    }
    if instance["task_id"] == "DD-05":
        leakage = load_json(project_root / "data" / "catalog" / "geographic_leakage_audit.json")
        evidence["boundary_near_time_pairs"] = leakage["overlap_checks"]["near_time_scene_pair_count"]
        evidence["spatiotemporal_near_duplicates"] = leakage["geospatial_checks"].get("spatiotemporal_near_duplicate_count")
    return {"check": f"dataset_discovery:{instance['task_id']}", "valid": valid, "evidence": evidence, "issues": missing}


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


def check_preprocessing_extended(instance: dict[str, Any], project_root: Path) -> dict[str, Any]:
    inventory, missing = _paths_evidence(instance)
    paired_audit = load_json(project_root / "data" / "catalog" / "paired_representation_audit.json")
    leakage = load_json(project_root / "data" / "catalog" / "geographic_leakage_audit.json")
    valid = not missing and bool(paired_audit["valid"])
    return {
        "check": f"preprocessing:{instance['task_id']}",
        "valid": valid,
        "evidence": {
            "inputs": inventory,
            "paired_representation_valid": paired_audit["valid"],
            "temporal_summary": leakage["split_temporal_summary"],
            "domain_bounds": leakage["geospatial_checks"].get("train_domain"),
        },
        "issues": missing,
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


def check_data_fusion_extended(instance: dict[str, Any], project_root: Path) -> dict[str, Any]:
    inventory, missing = _paths_evidence(instance)
    paired_audit = load_json(project_root / "data" / "catalog" / "paired_representation_audit.json")
    input_baseline = load_json(project_root / "data" / "catalog" / "input_baseline.json")
    valid = not missing and bool(paired_audit["valid"]) and set(input_baseline["models"]) == {"A", "B"}
    return {
        "check": f"data_fusion:{instance['task_id']}",
        "valid": valid,
        "evidence": {
            "inputs": inventory,
            "train_mae_norm": paired_audit["splits"]["train"]["overall_mae_norm"],
            "test_mae_norm": paired_audit["splits"]["test"]["overall_mae_norm"],
            "manifest_reconciles": (paired_audit.get("manifest_reconciliation") or {}).get("counts_reconcile"),
            "baseline_models": sorted(input_baseline["models"]),
        },
        "issues": missing,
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


def check_scientific_analysis_extended(instance: dict[str, Any], project_root: Path) -> dict[str, Any]:
    inventory, missing = _paths_evidence(instance)
    label_audit = load_json(project_root / "data" / "catalog" / "label_audit.json")
    leakage = load_json(project_root / "data" / "catalog" / "geographic_leakage_audit.json")
    valid = not missing and bool(label_audit["valid"])
    evidence: dict[str, Any] = {
        "inputs": inventory,
        "class_distribution": label_audit["class_distribution_comparison"],
        "temporal_summary": leakage["split_temporal_summary"],
        "domain": leakage["geospatial_checks"].get("train_domain"),
    }
    if instance["task_id"] == "SA-05":
        report = load_json(project_root / "data" / "catalog" / "model_backed_comparison_report.json")
        evidence["pilot_report_status"] = report["report_status"]
        evidence["scientific_validity_claimed"] = report["scientific_validity_claimed"]
        valid = valid and report["scientific_validity_claimed"] is False
    return {"check": f"scientific_analysis:{instance['task_id']}", "valid": valid, "evidence": evidence, "issues": missing}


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


def check_scientific_verification_extended(instance: dict[str, Any], project_root: Path) -> dict[str, Any]:
    inventory, missing = _paths_evidence(instance)
    task_id = instance["task_id"]
    evidence: dict[str, Any] = {"inputs": inventory}
    issues = list(missing)
    valid = not missing

    if task_id == "SV-01":
        paired_audit = load_json(project_root / "data" / "catalog" / "paired_representation_audit.json")
        label_audit = load_json(project_root / "data" / "catalog" / "label_audit.json")
        evidence["paired_audit_valid"] = paired_audit["valid"]
        evidence["label_audit_valid"] = label_audit["valid"]
        valid = valid and bool(paired_audit["valid"]) and bool(label_audit["valid"])
    elif task_id == "SV-02":
        leakage = load_json(project_root / "data" / "catalog" / "geographic_leakage_audit.json")
        evidence["leakage_status"] = leakage["status"]
        evidence["near_time_scene_pair_count"] = leakage["overlap_checks"]["near_time_scene_pair_count"]
        evidence["spatiotemporal_near_duplicate_count"] = leakage["geospatial_checks"].get("spatiotemporal_near_duplicate_count")
    elif task_id == "SV-04":
        prov = load_json(project_root / "data" / "catalog" / "replay_provenance_audit.json")
        evidence["provenance_valid_count"] = prov["provenance_valid_count"]
        evidence["row_count"] = prov["row_count"]
    elif task_id == "SV-05":
        report = load_json(project_root / "data" / "catalog" / "model_backed_comparison_report.json")
        evidence["report_status"] = report["report_status"]
        evidence["inferential_testing_enabled"] = report["inferential_testing_enabled"]
        evidence["scientific_validity_claimed"] = report["scientific_validity_claimed"]
        valid = valid and report["inferential_testing_enabled"] is False and report["scientific_validity_claimed"] is False

    return {"check": f"scientific_verification:{task_id}", "valid": valid, "evidence": evidence, "issues": issues}


CHECKERS = {
    "DD-01": check_dataset_discovery,
    "DD-02": check_dataset_semantics_and_scope,
    "DD-03": check_dataset_semantics_and_scope,
    "DD-04": check_dataset_semantics_and_scope,
    "DD-05": check_dataset_semantics_and_scope,
    "PP-01": check_preprocessing_extended,
    "PP-02": check_preprocessing,
    "PP-03": check_preprocessing_extended,
    "PP-04": check_preprocessing_extended,
    "PP-05": check_preprocessing_extended,
    "DF-01": check_data_fusion,
    "DF-02": check_data_fusion_extended,
    "DF-03": check_data_fusion_extended,
    "DF-04": check_data_fusion_extended,
    "DF-05": check_data_fusion_extended,
    "SA-01": check_scientific_analysis_extended,
    "SA-02": check_scientific_analysis,
    "SA-03": check_scientific_analysis_extended,
    "SA-04": check_scientific_analysis_extended,
    "SA-05": check_scientific_analysis_extended,
    "SV-01": check_scientific_verification_extended,
    "SV-02": check_scientific_verification_extended,
    "SV-03": check_scientific_verification,
    "SV-04": check_scientific_verification_extended,
    "SV-05": check_scientific_verification_extended,
}


def evaluate_instance(instance: dict[str, Any], project_root: str | Path) -> dict[str, Any]:
    """Evaluate one pilot or study instance and label its artifact as review-pending."""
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
