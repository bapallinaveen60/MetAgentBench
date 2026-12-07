"""Load and validate the benchmark task registry."""

from pathlib import Path
from typing import Any

import yaml

REQUIRED_FIELDS = {
    "task_id",
    "family",
    "title",
    "objective",
    "inputs",
    "expected_artifacts",
    "evidence_requirements",
    "metrics",
    "ground_truth_status",
}
FAMILIES = {
    "dataset_discovery",
    "preprocessing",
    "data_fusion",
    "scientific_analysis",
    "scientific_verification",
}


def load_tasks(path: str | Path) -> list[dict[str, Any]]:
    """Load task entries from a YAML registry and enforce its basic contract."""
    registry_path = Path(path)
    with registry_path.open("r", encoding="utf-8") as stream:
        document = yaml.safe_load(stream) or {}
    tasks = document.get("tasks", [])
    if not isinstance(tasks, list):
        raise ValueError("Registry field 'tasks' must be a list")
    validate_tasks(tasks)
    return tasks


def validate_tasks(tasks: list[dict[str, Any]]) -> None:
    """Validate uniqueness, family coverage, and required fields."""
    identifiers = [task.get("task_id") for task in tasks]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("Task IDs must be unique")
    for task in tasks:
        missing = REQUIRED_FIELDS - task.keys()
        if missing:
            raise ValueError(f"{task.get('task_id', '<unknown>')} missing {sorted(missing)}")
        if task["family"] not in FAMILIES:
            raise ValueError(f"Unknown task family: {task['family']}")
        if task["ground_truth_status"] != "pending":
            raise ValueError("MVP tasks must remain ground_truth_status: pending")
