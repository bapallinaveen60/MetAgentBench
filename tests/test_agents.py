from pathlib import Path

from metagentbench.agents import ROLE_BY_TASK, run_coordinated_instance


def test_role_routing_covers_pilot_tasks():
    assert set(ROLE_BY_TASK) == {"DD-01", "PP-02", "DF-01", "SA-02", "SV-03"}
    assert all("coordinator" in roles and "verifier" in roles for roles in ROLE_BY_TASK.values())


def test_coordinator_writes_evidence_only_artifacts(tmp_path: Path):
    project_root = Path(__file__).parents[1]
    instance = {
        "instance_id": "TEST-DD-01",
        "task_id": "DD-01",
        "title": "Test",
        "input_files": [str(project_root / "README.md")],
    }
    result = run_coordinated_instance(instance, project_root, tmp_path / "runs")
    assert result["review_status"] == "pending"
    assert (tmp_path / "runs" / "TEST-DD-01" / "agent_trace.jsonl").exists()
    coordinator = tmp_path / "runs" / "TEST-DD-01" / "artifacts" / "coordinator.json"
    assert '"claims": []' in coordinator.read_text(encoding="utf-8")
