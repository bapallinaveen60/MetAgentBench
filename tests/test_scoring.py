import json
from pathlib import Path

from metagentbench.agents import run_single_agent_instance
from metagentbench.scoring import score_evidence_run


def test_evidence_score_is_diagnostic_and_preserves_no_claims(tmp_path: Path):
    project_root = Path(__file__).parents[1]
    instance = {
        "instance_id": "TEST-SCORE-01",
        "task_id": "SV-03",
        "title": "Test",
        "input_files": [],
        "required_artifacts": ["provenance_audit"],
    }
    run_root = tmp_path / "runs"
    run_single_agent_instance(instance, project_root, run_root)
    score = score_evidence_run(instance, run_root / instance["instance_id"], "single_agent")
    assert score["score_status"] == "diagnostic_only_evidence_contract"
    assert score["scientific_validity_claimed"] is False
    assert score["metrics"]["unsupported_claim_rate"] == 0.0
    artifact = run_root / instance["instance_id"] / "artifacts" / "single_agent.json"
    assert json.loads(artifact.read_text(encoding="utf-8"))["claims"] == []
