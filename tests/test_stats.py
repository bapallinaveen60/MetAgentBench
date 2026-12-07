from metagentbench.stats import (
    PRIMARY_WORKFLOW_METRICS,
    evaluate_inferential_comparison,
    holm_bonferroni,
    paired_bootstrap_ci,
    paired_sign_flip_p_value,
)


def test_paired_bootstrap_and_holm_bonferroni_behave_as_specified():
    a = [0.0] * 25
    b = [1.0] * 25
    ci = paired_bootstrap_ci(a, b, resamples=1000, seed=42)
    assert ci["mean_diff_b_minus_a"] == 1.0
    assert ci["ci_percentile_95"] == [1.0, 1.0]
    p = paired_sign_flip_p_value(a, b, resamples=1000, seed=42)
    assert p < 0.01

    holm = holm_bonferroni([0.001, 0.02, 0.04, 0.5, 0.8], alpha=0.05)
    assert holm[0]["holm_adjusted_p"] == 0.005
    assert holm[0]["significant_at_alpha"] is True
    assert holm[4]["significant_at_alpha"] is False


def test_inferential_comparison_blocks_pilot_and_unreviewed_runs():
    pilot_report = {"instance_count": 5, "rows": []}
    blocked_pilot = evaluate_inferential_comparison(pilot_report, reference_gate_status="approved_for_reference_promotion")
    assert blocked_pilot["inferential_testing_enabled"] is False
    assert blocked_pilot["status"] == "blocked_below_full_study_task_count"

    unreviewed = {"instance_count": 25, "rows": []}
    blocked_review = evaluate_inferential_comparison(unreviewed, reference_gate_status="blocked_pending_human_review")
    assert blocked_review["inferential_testing_enabled"] is False
    assert blocked_review["status"] == "blocked_pending_human_reference_review"


def test_inferential_comparison_runs_when_full_study_and_review_gate_pass():
    rows = []
    for idx in range(25):
        inst_id = f"STUDY-T-{idx:02d}"
        rows.append({"instance_id": inst_id, "arm": "single_agent", "metrics": {m: 0.4 for m in PRIMARY_WORKFLOW_METRICS}})
        rows.append({"instance_id": inst_id, "arm": "multi_agent", "metrics": {m: 0.8 for m in PRIMARY_WORKFLOW_METRICS}})
    report = {"instance_count": 25, "rows": rows}
    result = evaluate_inferential_comparison(report, reference_gate_status="approved_for_reference_promotion")
    assert result["inferential_testing_enabled"] is True
    assert result["paired_instance_count"] == 25
    for metric in PRIMARY_WORKFLOW_METRICS:
        comp = result["comparisons"][metric]
        assert comp["mean_diff_b_minus_a"] == 0.4
        assert comp["significant_at_alpha"] is True
