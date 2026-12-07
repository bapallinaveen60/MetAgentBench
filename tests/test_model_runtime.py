from pathlib import Path

import pytest
import yaml

from metagentbench.model_runtime import AgentRequest, OpenAIResponsesBackend, UnconfiguredBackend, create_backend


def test_runtime_is_disabled_by_default():
    config = yaml.safe_load((Path(__file__).parents[1] / "configs" / "agent_runtime.yaml").read_text(encoding="utf-8"))
    backend = create_backend(config)
    assert isinstance(backend, UnconfiguredBackend)
    with pytest.raises(RuntimeError, match="disabled"):
        backend.run(AgentRequest(task_id="DD-01", prompt="test"))


def test_openai_backend_maps_response_without_network():
    class Response:
        output_text = "evidence-backed response"
        usage = {"total_tokens": 7}

    class Responses:
        def create(self, **kwargs):
            assert kwargs == {"model": "test-model", "input": "test"}
            return Response()

    class Client:
        responses = Responses()

    backend = OpenAIResponsesBackend("test-model", client=Client())
    result = backend.run(AgentRequest(task_id="DD-01", prompt="test", evidence={"source_paths": ["source.md"]}))
    assert result.text == "evidence-backed response"
    assert result.evidence_references == ["source.md"]
