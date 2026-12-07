import json
import subprocess
import sys
from pathlib import Path

import yaml

from metagentbench.agents import ROLE_BY_TASK
from metagentbench.pilot_checks import CHECKERS, evaluate_instance
from metagentbench.registry import load_tasks
from metagentbench.scoring import render_comparison_report_markdown


ROOT = Path(__file__).parents[1]


def test_study_instances_cover_all_25_tasks_and_roles():
    tasks = load_tasks(ROOT / "benchmark" / "tasks.yaml")
    task_ids = {t["task_id"] for t in tasks}
    study = yaml.safe_load((ROOT / "benchmark" / "study_instances.yaml").read_text(encoding="utf-8"))
    instances = study["instances"]

    assert len(instances) == 25
    assert {inst["task_id"] for inst in instances} == task_ids
    assert set(ROLE_BY_TASK) == task_ids
    assert set(CHECKERS) == task_ids
    assert all(inst["ground_truth_status"] == "pending" for inst in instances)
    assert all(inst["input_files"] and inst["required_artifacts"] and inst["review_checks"] for inst in instances)


def test_all_25_study_instances_pass_deterministic_checks_while_staying_pending():
    study = yaml.safe_load((ROOT / "benchmark" / "study_instances.yaml").read_text(encoding="utf-8"))
    for instance in study["instances"]:
        result = evaluate_instance(instance, ROOT)
        assert result["reference_status"] == "candidate_pending_human_review"
        assert result["ground_truth_status"] == "pending"
        assert result["automated_check"]["valid"] is True, instance["instance_id"]


def test_study_runner_fails_closed_when_reference_gate_is_blocked(tmp_path: Path):
    gate_path = tmp_path / "review_gate.json"
    gate_path.write_text(
        json.dumps({"status": "blocked_pending_human_review", "approved_count": 0, "candidate_count": 25}),
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_study_comparison.py"), "--gate-path", str(gate_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "blocked_pending_human_review" in result.stderr


def test_study_scorer_fails_closed_when_unapproved_and_renders_inferential_markdown(tmp_path: Path):
    run_dir = tmp_path / "study_run"
    run_dir.mkdir()
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "score_study_comparison.py"),
            "--run-dir",
            str(run_dir),
            "--review-path",
            str(tmp_path / "missing_review.json"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "Approval record missing" in result.stderr

    md = render_comparison_report_markdown(
        {
            "run_id": "study-test",
            "report_status": "study_comparison",
            "review_approval": {"status": "approved_for_scoring", "reviewer": "tester", "reviewed_at": "2026-12-08"},
            "instance_count": 25,
            "scored_row_count": 50,
            "ground_truth_status": "pending",
            "inferential_testing_enabled": True,
            "arms": {"single_agent": {}, "multi_agent": {}},
            "rows": [],
            "architectural_findings": [],
            "inferential_comparison": {
                "inferential_testing_enabled": True,
                "paired_instance_count": 25,
                "resamples": 1000,
                "seed": 42,
                "alpha": 0.05,
                "comparisons": {
                    "evidence_quality": {
                        "mean_diff_b_minus_a": 0.25,
                        "ci_percentile_95": [0.1, 0.4],
                        "unadjusted_p": 0.001,
                        "holm_adjusted_p": 0.005,
                        "significant_at_alpha": True,
                    }
                },
            },
        }
    )
    assert "Inferential comparison (paired bootstrap & Holm-Bonferroni)" in md
    assert "Holm adjusted p" in md
