import json
from pathlib import Path

from metagentbench.runner import inventory_path, run_instance


def test_inventory_hashes_small_files(tmp_path: Path):
    source = tmp_path / "input.txt"
    source.write_text("study input", encoding="utf-8")
    inventory = inventory_path(source)
    assert inventory["exists"]
    assert inventory["kind"] == "file"
    assert inventory["sha256"]


def test_run_instance_writes_contract_files(tmp_path: Path):
    source = tmp_path / "input.csv"
    source.write_text("value\n1\n", encoding="utf-8")
    instance = {
        "instance_id": "TEST-01",
        "task_id": "DD-01",
        "title": "Test instance",
        "input_files": [str(source)],
        "automated_checks": ["all_paths_exist"],
        "required_artifacts": ["catalog"],
        "review_checks": ["source_supported"],
        "reference_artifacts": [],
        "ground_truth_status": "pending",
    }
    record = run_instance(instance, tmp_path / "runs")
    instance_root = tmp_path / "runs" / "TEST-01"
    assert record["status"] == "ready_for_agent"
    assert (instance_root / "run.json").exists()
    assert (instance_root / "trace.jsonl").exists()
    review = json.loads((instance_root / "review.json").read_text(encoding="utf-8"))
    assert review["status"] == "pending"
