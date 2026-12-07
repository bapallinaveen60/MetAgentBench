import json
from pathlib import Path

from metagentbench.agents import run_model_coordinated_instance, run_model_single_agent_instance
from metagentbench.model_runtime import AgentResponse
from metagentbench.provenance import validate_instance_provenance, validate_run_provenance


class _FakeBackend:
    def run(self, request):
        return AgentResponse(
            text="Evidence-backed note citing source.csv. Limitation: checksum deferred for large assets.",
            claims=[],
            evidence_references=list(request.evidence.get("source_paths", [])),
            backend="fake:model",
            usage={"prompt_eval_count": 100, "eval_count": 30},
        )


def test_model_runs_emit_replayable_manifest_and_pass_provenance_validation(tmp_path: Path):
    project_root = Path(__file__).parents[1]
    source = tmp_path / "source.csv"
    source.write_text("col\n1\n", encoding="utf-8")
    pilot_path = tmp_path / "pilot.yaml"
    pilot_path.write_text(
        "\n".join(
            [
                'pilot_version: "0.1"',
                "instances:",
                "  - instance_id: TEST-PROV-01",
                "    task_id: DD-01",
                "    title: Test provenance",
                f"    input_files: ['{source.as_posix()}']",
                "    required_artifacts: [dataset_catalog]",
            ]
        ),
        encoding="utf-8",
    )
    instance = {
        "instance_id": "TEST-PROV-01",
        "task_id": "DD-01",
        "title": "Test provenance",
        "input_files": [str(source)],
        "required_artifacts": ["dataset_catalog"],
    }
    run_root = tmp_path / "run"
    cfg = {"provider": "fake", "model": "fake:model", "budget": {"max_tokens": 384}}
    backend = _FakeBackend()
    run_model_single_agent_instance(instance, project_root, run_root / "single_agent", backend, runtime_config=cfg)
    run_model_coordinated_instance(instance, project_root, run_root / "multi_agent", backend, runtime_config=cfg)

    assert (run_root / "single_agent" / "TEST-PROV-01" / "run_manifest.json").exists()
    assert (run_root / "multi_agent" / "TEST-PROV-01" / "run_manifest.json").exists()

    report = validate_run_provenance(run_root, pilot_path, datasets_config_path=project_root / "configs" / "datasets.yaml")
    assert report["row_count"] == 2
    assert report["all_provenance_valid"] is True
    assert report["all_fully_replayable"] is True
    assert report["ground_truth_status"] == "pending"


def test_provenance_validation_detects_modified_input_file_hash(tmp_path: Path):
    project_root = Path(__file__).parents[1]
    source = tmp_path / "source.csv"
    source.write_text("col\n1\n", encoding="utf-8")
    instance = {
        "instance_id": "TEST-HASH-01",
        "task_id": "DD-01",
        "title": "Test hash check",
        "input_files": [str(source)],
        "required_artifacts": ["dataset_catalog"],
    }
    run_root = tmp_path / "run"
    run_model_single_agent_instance(instance, project_root, run_root / "single_agent", _FakeBackend())

    # Modify the source file after the run; hash verification must fail
    source.write_text("col\n2\n", encoding="utf-8")
    result = validate_instance_provenance(instance, run_root / "single_agent" / "TEST-HASH-01", "single_agent")
    assert result["provenance_valid"] is False
    assert result["fully_replayable"] is False
    assert result["checks"]["small_file_hash_mismatches"] == [str(source)]


def test_provenance_validation_flags_non_monotonic_trace(tmp_path: Path):
    inst_dir = tmp_path / "single_agent" / "TEST-TRACE-01"
    (inst_dir / "artifacts").mkdir(parents=True)
    (inst_dir / "artifacts" / "single_agent.json").write_text(
        json.dumps(
            {
                "instance_id": "TEST-TRACE-01",
                "role": "single_agent",
                "backend": "fake:model",
                "evidence_references": [],
                "usage": {"prompt_eval_count": 1, "eval_count": 1},
            }
        ),
        encoding="utf-8",
    )
    (inst_dir / "single_agent_trace.jsonl").write_text(
        "\n".join(
            [
                json.dumps({"event": "model_single_agent_started", "timestamp": "2026-12-08T00:00:05+00:00"}),
                json.dumps({"event": "verification_completed", "timestamp": "2026-12-08T00:00:01+00:00", "valid": True}),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    result = validate_instance_provenance(
        {"instance_id": "TEST-TRACE-01", "task_id": "DD-01", "input_files": []},
        inst_dir,
        "single_agent",
    )
    assert result["checks"]["trace_timestamps_monotonic"] is False
    assert result["provenance_valid"] is False
