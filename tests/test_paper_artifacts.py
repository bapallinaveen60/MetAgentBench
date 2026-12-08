"""Tests for reproducible IEEE SPACE 2027 paper table and figure generation."""

from __future__ import annotations

from pathlib import Path

from metagentbench.paper_artifacts import build_all_paper_artifacts


ROOT = Path(__file__).resolve().parents[1]


def test_build_all_paper_artifacts_generates_expected_tables_and_figures(tmp_path: Path) -> None:
    summary = build_all_paper_artifacts(ROOT, tmp_path / "paper")
    assert summary["family_count"] == 5
    assert summary["ground_truth_status"] == "pending"
    assert summary["table_count"] == 8
    assert summary["figure_count"] == 6

    expected_tables = [
        "table1_study_workflow_inferential.csv",
        "table1_study_workflow_inferential.tex",
        "table2_family_breakdown.csv",
        "table2_family_breakdown.tex",
        "table3_pilot_vs_study_ablation.csv",
        "table3_pilot_vs_study_ablation.tex",
        "table4_domain_baselines_sensitivity.csv",
        "table4_domain_baselines_sensitivity.tex",
    ]
    for name in expected_tables:
        path = tmp_path / "paper" / "tables" / name
        assert path.exists(), f"Missing generated table: {name}"
        assert path.stat().st_size > 0

    expected_figures = [
        "fig1_architecture_pipeline.png",
        "fig1_architecture_pipeline.pdf",
        "fig2_family_tokens_vs_metrics.png",
        "fig2_family_tokens_vs_metrics.pdf",
        "fig3_bootstrap_and_pilot_ablation.png",
        "fig3_bootstrap_and_pilot_ablation.pdf",
    ]
    for name in expected_figures:
        path = tmp_path / "paper" / "figures" / name
        assert path.exists(), f"Missing generated figure: {name}"
        assert path.stat().st_size > 0
