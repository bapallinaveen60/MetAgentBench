from pathlib import Path

import pytest
import yaml

from metagentbench.model_runtime import AgentRequest, OllamaChatBackend, OpenAIResponsesBackend, UnconfiguredBackend, create_backend


def test_runtime_fails_closed_when_disabled():
    backend = create_backend({"enabled": False})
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


def test_ollama_backend_maps_local_response_without_network():
    class Response:
        def read(self):
            return b'{"message":{"content":"local response"},"eval_count":4}'

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def opener(http_request, timeout):
        assert http_request.full_url == "http://localhost:11434/api/chat"
        assert timeout == 120
        return Response()

    backend = OllamaChatBackend("qwen3:8b", opener=opener)
    result = backend.run(AgentRequest(task_id="DD-01", prompt="test"))
    assert result.text == "local response"
    assert result.backend == "ollama:qwen3:8b"
