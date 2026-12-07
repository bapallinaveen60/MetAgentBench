import json
import subprocess
import sys
from pathlib import Path

from metagentbench.agents import (
    ROLE_BY_TASK,
    run_model_coordinated_instance,
    run_model_single_agent_instance,
    run_single_agent_instance,
)
from metagentbench.model_runtime import AgentResponse
from metagentbench.scoring import (
    build_comparison_report,
    render_comparison_report_markdown,
    score_evidence_run,
    score_workflow_run,
)


class _FakeModelBackend:
    def __init__(self, text: str = "Factual note citing input.csv. Missing evidence: checksum deferred."):
        self.text = text

    def run(self, request):
        return AgentResponse(
            text=self.text,
            claims=[],
            evidence_references=list(request.evidence.get("source_paths", [])),
            backend="fake:model",
            usage={"prompt_eval_count": 100, "eval_count": 40},
        )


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


def test_workflow_score_preserves_safeguards_and_rewards_synthesis_and_handoff(tmp_path: Path):
    project_root = Path(__file__).parents[1]
    source = tmp_path / "input.csv"
    source.write_text("a\n1\n", encoding="utf-8")
    instance = {
        "instance_id": "TEST-WF-01",
        "task_id": "DD-01",
        "title": "Test",
        "input_files": [str(source)],
        "required_artifacts": ["dataset_catalog", "source_provenance_table"],
    }
    backend = _FakeModelBackend()
    run_model_single_agent_instance(instance, project_root, tmp_path / "single_agent", backend)
    run_model_coordinated_instance(instance, project_root, tmp_path / "multi_agent", backend)

    single_score = score_workflow_run(instance, tmp_path / "single_agent" / "TEST-WF-01", "single_agent", max_requests_budget=1)
    multi_score = score_workflow_run(instance, tmp_path / "multi_agent" / "TEST-WF-01", "multi_agent", max_requests_budget=5)

    for score in (single_score, multi_score):
        assert score["ground_truth_status"] == "pending"
        assert score["scientific_validity_claimed"] is False
        assert score["metrics"]["artifact_completeness"] == 0.0
        assert score["metrics"]["provenance_completeness"] == 1.0
        assert score["metrics"]["evidence_quality"] == 1.0
        assert score["metrics"]["reproducibility"] == 1.0
        assert score["metrics"]["limitation_quality"] == 0.8
        assert score["metrics"]["trace_completeness"] == 1.0
        assert score["metrics"]["unsupported_claim_rate"] == 0.0
        assert score["diagnostics"]["role_artifact_completeness"] == 1.0
        assert score["diagnostics"]["within_request_budget"] is True

    assert multi_score["diagnostics"]["has_coordinator_synthesis"] is True
    assert multi_score["diagnostics"]["has_verifier_handoff"] is True
    assert multi_score["usage"]["request_count"] == len(ROLE_BY_TASK["DD-01"])


def test_workflow_score_penalizes_missing_synthesis_and_non_disclosure_boilerplate(tmp_path: Path):
    inst_dir = tmp_path / "multi_agent" / "TEST-NOSYN-01"
    artifacts_dir = inst_dir / "artifacts"
    artifacts_dir.mkdir(parents=True)
    source = tmp_path / "input.csv"
    source.write_text("a\n1\n", encoding="utf-8")
    instance = {
        "instance_id": "TEST-NOSYN-01",
        "task_id": "DD-01",
        "input_files": [str(source)],
        "required_artifacts": ["dataset_catalog"],
    }
    for role in ROLE_BY_TASK["DD-01"]:
        (artifacts_dir / f"{role}.json").write_text(
            json.dumps(
                {
                    "instance_id": "TEST-NOSYN-01",
                    "role": role,
                    "mode": "model_backed",
                    "backend": "fake:model",
                    "response_text": "Check passed. Missing evidence: None explicitly stated.",
                    "evidence_references": [str(source)],
                    "usage": {"prompt_eval_count": 50, "eval_count": 20},
                    "claims": [],
                    "assumptions": [],
                    "review_status": "pending",
                    "ground_truth_status": "pending",
                }
            ),
            encoding="utf-8",
        )
    events = []
    for role in ROLE_BY_TASK["DD-01"]:
        events.append(json.dumps({"event": "model_role_started", "role": role}))
        events.append(json.dumps({"event": "model_role_completed", "role": role}))
    events.append(json.dumps({"event": "verification_completed", "valid": True}))
    (inst_dir / "agent_trace.jsonl").write_text("\n".join(events) + "\n", encoding="utf-8")

    score = score_workflow_run(instance, inst_dir, "multi_agent")
    assert score["diagnostics"]["has_coordinator_synthesis"] is False
    assert score["diagnostics"]["has_verifier_handoff"] is False
    assert score["metrics"]["evidence_quality"] == 0.5
    assert score["metrics"]["limitation_quality"] == 0.0
    assert score["metrics"]["provenance_completeness"] == 0.6667
    assert score["metrics"]["reproducibility"] == 0.75


def test_workflow_score_flags_incomplete_trace_and_failed_verification(tmp_path: Path):
    inst_dir = tmp_path / "multi_agent" / "TEST-FAIL-01"
    artifacts_dir = inst_dir / "artifacts"
    artifacts_dir.mkdir(parents=True)
    instance = {
        "instance_id": "TEST-FAIL-01",
        "task_id": "DD-01",
        "input_files": [],
        "required_artifacts": ["dataset_catalog"],
    }
    (artifacts_dir / "coordinator.json").write_text(
        json.dumps(
            {
                "instance_id": "TEST-FAIL-01",
                "role": "coordinator",
                "mode": "model_backed",
                "backend": "fake:model",
                "response_text": "Note without claims.",
                "evidence_references": [],
                "usage": {"prompt_eval_count": 10, "eval_count": 5},
                "claims": [{"text": "unverified"}],
                "assumptions": [],
                "review_status": "pending",
                "ground_truth_status": "pending",
            }
        ),
        encoding="utf-8",
    )
    (inst_dir / "agent_trace.jsonl").write_text(
        "\n".join(
            [
                json.dumps({"event": "model_role_started", "role": "coordinator"}),
                json.dumps({"event": "model_role_completed", "role": "coordinator"}),
                json.dumps({"event": "verification_completed", "valid": False}),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    score = score_workflow_run(instance, inst_dir, "multi_agent")
    assert score["metrics"]["evidence_quality"] == 0.0
    assert score["metrics"]["trace_completeness"] < 1.0
    assert score["metrics"]["unsupported_claim_rate"] is None


def test_comparison_report_is_descriptive_and_preserves_safeguards(tmp_path: Path):
    project_root = Path(__file__).parents[1]
    source = tmp_path / "input.csv"
    source.write_text("a\n1\n", encoding="utf-8")
    pilot_path = tmp_path / "pilot.yaml"
    pilot_path.write_text(
        "\n".join(
            [
                'pilot_version: "0.1"',
                "instances:",
                "  - instance_id: TEST-DD-01",
                "    task_id: DD-01",
                "    title: Test",
                f"    input_files: ['{source.as_posix()}']",
                "    required_artifacts: [dataset_catalog]",
            ]
        ),
        encoding="utf-8",
    )
    run_root = tmp_path / "run"
    instance = {
        "instance_id": "TEST-DD-01",
        "task_id": "DD-01",
        "title": "Test",
        "input_files": [str(source)],
        "required_artifacts": ["dataset_catalog"],
    }
    backend = _FakeModelBackend()
    run_model_single_agent_instance(instance, project_root, run_root / "single_agent", backend)
    run_model_coordinated_instance(instance, project_root, run_root / "multi_agent", backend)
    review_path = tmp_path / "review.json"
    review_path.write_text(
        json.dumps({"status": "approved_for_scoring", "reviewer": "tester", "reviewed_at": "2026-12-07", "scientific_experiment_claimed": False}),
        encoding="utf-8",
    )

    report = build_comparison_report(run_root, pilot_path, review_path=review_path, protocol_path=project_root / "configs" / "experiment_protocol.yaml")
    assert report["report_status"] == "descriptive_pilot_comparison_no_scientific_claims"
    assert report["ground_truth_status"] == "pending"
    assert report["scientific_validity_claimed"] is False
    assert report["inferential_testing_enabled"] is False
    assert report["scored_row_count"] == 2
    assert report["arms"]["single_agent"]["compute_usage"]["total_requests"] == 1
    assert report["arms"]["multi_agent"]["compute_usage"]["total_requests"] == len(ROLE_BY_TASK["DD-01"])

    md = render_comparison_report_markdown(report)
    assert "ground_truth_status" in md
    assert "inferential testing" in md.lower()
    assert "p-value" not in md.lower()


def test_scoring_cli_blocks_unapproved_run(tmp_path: Path):
    project_root = Path(__file__).parents[1]
    run_dir = tmp_path / "unapproved_run"
    run_dir.mkdir()
    result = subprocess.run(
        [
            sys.executable,
            str(project_root / "scripts" / "score_model_backed_comparison.py"),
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


def test_structured_deliverables_score_full_artifact_and_limitation_quality(tmp_path: Path):
    from metagentbench.provenance import validate_instance_provenance

    project_root = Path(__file__).parents[1]
    source = tmp_path / "input.csv"
    source.write_text("a\n1\n", encoding="utf-8")
    instance = {
        "instance_id": "TEST-FULL-01",
        "task_id": "DD-01",
        "title": "Full structured test",
        "input_files": [str(source)],
        "required_artifacts": ["dataset_catalog", "limitation_register"],
    }

    class _StructuredBackend:
        def run(self, request):
            return AgentResponse(
                text=json.dumps(
                    {
                        "summary": "Review citing input.csv; limitation: checksum deferred.",
                        "deliverables": {
                            "dataset_catalog": "input.csv inventoried",
                            "limitation_register": "deferred checksum limitation",
                        },
                        "assumptions": ["Deferred checksum on large external archives."],
                    }
                ),
                claims=[],
                evidence_references=list(request.evidence.get("source_paths", [])),
                backend="fake:model",
                usage={"prompt_eval_count": 80, "eval_count": 40},
            )

    run_model_coordinated_instance(instance, project_root, tmp_path / "multi_agent", _StructuredBackend())
    inst_dir = tmp_path / "multi_agent" / "TEST-FULL-01"
    score = score_workflow_run(instance, inst_dir, "multi_agent", max_requests_budget=5)
    assert score["metrics"]["artifact_completeness"] == 1.0
    assert score["metrics"]["limitation_quality"] == 1.0
    assert score["metrics"]["evidence_quality"] == 1.0
    assert score["metrics"]["reproducibility"] == 1.0
    assert score["metrics"]["provenance_completeness"] == 1.0
    assert score["metrics"]["unsupported_claim_rate"] == 0.0

    prov = validate_instance_provenance(instance, inst_dir, "multi_agent")
    assert prov["provenance_valid"] is True
    assert prov["fully_replayable"] is True
