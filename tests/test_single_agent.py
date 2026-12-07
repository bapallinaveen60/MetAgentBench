from pathlib import Path

from metagentbench.agents import run_single_agent_instance


def test_single_agent_writes_pending_evidence_artifact(tmp_path: Path):
    project_root = Path(__file__).parents[1]
    instance = {
        "instance_id": "TEST-SINGLE-01",
        "task_id": "SV-03",
        "title": "Test",
        "input_files": [],
    }
    result = run_single_agent_instance(instance, project_root, tmp_path / "runs")
    artifact = tmp_path / "runs" / "TEST-SINGLE-01" / "artifacts" / "single_agent.json"
    assert result["review_status"] == "pending"
    assert '"claims": []' in artifact.read_text(encoding="utf-8")
