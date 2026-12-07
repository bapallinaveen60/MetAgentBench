from pathlib import Path

from metagentbench.pilot_checks import evaluate_instance


def test_evaluate_instance_keeps_reference_pending():
    project_root = Path(__file__).parents[1]
    instance = {
        "instance_id": "PILOT-SV-03",
        "task_id": "SV-03",
        "input_files": [],
    }
    result = evaluate_instance(instance, project_root)
    assert result["reference_status"] == "candidate_pending_human_review"
    assert result["ground_truth_status"] == "pending"
    assert result["automated_check"]["valid"]
