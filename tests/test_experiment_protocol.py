from pathlib import Path

import yaml


def test_experiment_protocol_is_design_only():
    path = Path(__file__).parents[1] / "configs" / "experiment_protocol.yaml"
    protocol = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert protocol["status"] == "design_only_no_new_experiments_run"
    assert protocol["controls"]["no_ground_truth_promotion_without_review"] is True
    assert protocol["comparison_arms"][0]["status"] == "completed"
    assert any(arm["status"] == "deterministic_role_stub_only" for arm in protocol["comparison_arms"])
