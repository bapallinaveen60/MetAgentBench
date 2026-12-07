import json
from pathlib import Path

from metagentbench.agents import (
    ROLE_BY_TASK,
    parse_structured_response,
    run_coordinated_instance,
    run_model_coordinated_instance,
    run_model_single_agent_instance,
)


def test_role_routing_covers_pilot_tasks():
    assert {"DD-01", "PP-02", "DF-01", "SA-02", "SV-03"} <= set(ROLE_BY_TASK)
    assert len(ROLE_BY_TASK) == 25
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


class FakeBackend:
    def __init__(self):
        self.calls = []

    def run(self, request):
        self.calls.append(request)
        from metagentbench.model_runtime import AgentResponse
        return AgentResponse("evidence-backed model note", [], list(request.evidence.get("source_paths", [])), "fake:model", {"eval_count": 1})


def test_model_backed_arms_preserve_outputs_and_traces(tmp_path: Path):
    project_root = Path(__file__).parents[1]
    instance = {"instance_id": "TEST-DD-02", "task_id": "DD-01", "title": "Test", "input_files": [str(project_root / "README.md")]}
    backend = FakeBackend()
    single = run_model_single_agent_instance(instance, project_root, tmp_path / "single", backend)
    multi = run_model_coordinated_instance(instance, project_root, tmp_path / "multi", backend)
    assert single["backend"] == "fake:model"
    assert multi["request_count"] == len(ROLE_BY_TASK["DD-01"])
    assert multi["execution_order"] == ["data_steward", "coordinator", "verifier"]
    assert multi["has_coordinator_synthesis"] is True
    assert multi["has_verifier_handoff"] is True
    assert [req.task_id for req in backend.calls] == [
        "TEST-DD-02",
        "TEST-DD-02:data_steward",
        "TEST-DD-02:coordinator",
        "TEST-DD-02:verifier",
    ]
    assert (tmp_path / "single" / "TEST-DD-02" / "single_agent_trace.jsonl").exists()
    coord_artifact = json.loads((tmp_path / "multi" / "TEST-DD-02" / "artifacts" / "coordinator.json").read_text(encoding="utf-8"))
    verifier_artifact = json.loads((tmp_path / "multi" / "TEST-DD-02" / "artifacts" / "verifier.json").read_text(encoding="utf-8"))
    assert coord_artifact["synthesized_from_roles"] == ["data_steward"]
    assert verifier_artifact["handoff_from_roles"] == ["data_steward", "coordinator"]
    trace_events = [
        json.loads(line)["event"]
        for line in (tmp_path / "multi" / "TEST-DD-02" / "agent_trace.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert "coordinator_synthesis_completed" in trace_events
    assert "verifier_handoff_completed" in trace_events


def test_parse_structured_response_supports_json_and_markdown_sections():
    json_text = (
        '```json\n{"summary": "ok", "deliverables": {"dataset_catalog": {"files": 2}}, '
        '"assumptions": ["Large file checksums deferred"]}\n```'
    )
    parsed_json = parse_structured_response(json_text, ["dataset_catalog", "limitation_register"])
    assert parsed_json["parsed_format"] == "json"
    assert parsed_json["deliverables"] == {"dataset_catalog": {"files": 2}}
    assert parsed_json["assumptions"] == ["Large file checksums deferred"]

    md_text = "## Dataset Catalog\nContains train.npz.\n\n## Limitations\n- Checksums deferred.\n"
    parsed_md = parse_structured_response(md_text, ["dataset_catalog", "limitation_register"])
    assert parsed_md["parsed_format"] == "markdown_sections"
    assert parsed_md["deliverables"] == {"dataset_catalog": "Contains train.npz."}
    assert parsed_md["assumptions"] == ["Checksums deferred."]

    plain = parse_structured_response("Plain note without sections.", ["dataset_catalog"])
    assert plain == {"deliverables": {}, "assumptions": [], "parsed_format": "plain_text"}

    truncated = (
        '{\n  "summary": "train.npz and test.npz checked.",\n'
        '  "deliverables": {"dataset_catalog": "train.npz and test.npz"},\n'
        '  "assumptions": ["Checksums deferred.", "Truncated item'
    )
    repaired = parse_structured_response(truncated, ["dataset_catalog", "limitation_register"])
    assert repaired["parsed_format"] == "json"
    assert repaired["deliverables"] == {"dataset_catalog": "train.npz and test.npz"}
    assert repaired["assumptions"] == ["Checksums deferred.", "Truncated item"]


class _StructuredFakeBackend:
    def run(self, request):
        from metagentbench.model_runtime import AgentResponse

        payload = {
            "summary": "Evidence review citing README.md; checksum deferred.",
            "deliverables": {
                "dataset_catalog": "Catalog referencing README.md",
                "limitation_register": "Deferred checksum limitation noted",
            },
            "assumptions": ["Large external files retain deferred checksums."],
        }
        return AgentResponse(
            json.dumps(payload),
            [],
            list(request.evidence.get("source_paths", [])),
            "fake:structured",
            {"prompt_eval_count": 50, "eval_count": 30},
        )


def test_structured_deliverables_and_assumptions_written_for_both_arms(tmp_path: Path):
    project_root = Path(__file__).parents[1]
    instance = {
        "instance_id": "TEST-STRUCT-01",
        "task_id": "DD-01",
        "title": "Structured test",
        "input_files": [str(project_root / "README.md")],
        "required_artifacts": ["dataset_catalog", "limitation_register"],
    }
    backend = _StructuredFakeBackend()
    single = run_model_single_agent_instance(instance, project_root, tmp_path / "single", backend)
    multi = run_model_coordinated_instance(instance, project_root, tmp_path / "multi", backend)

    assert single["deliverable_count"] == 2
    assert single["assumption_count"] == 1
    assert multi["deliverable_count"] == 2

    for arm in ("single", "multi"):
        catalog = json.loads((tmp_path / arm / "TEST-STRUCT-01" / "artifacts" / "dataset_catalog.json").read_text(encoding="utf-8"))
        assert catalog["claims"] == []
        assert catalog["ground_truth_status"] == "pending"
        assert catalog["scientific_claims_approved"] is False
