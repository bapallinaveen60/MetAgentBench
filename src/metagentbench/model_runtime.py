"""Provider-neutral contract for model-backed agent execution."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import yaml
from urllib import request as urllib_request


@dataclass(frozen=True)
class AgentRequest:
    task_id: str
    prompt: str
    evidence: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class AgentResponse:
    text: str
    claims: list[dict[str, Any]]
    evidence_references: list[str]
    backend: str
    usage: dict[str, Any] = field(default_factory=dict)


class AgentBackend(Protocol):
    """Minimal interface required by the coordinator for a model backend."""

    def run(self, request: AgentRequest) -> AgentResponse:
        ...


class UnconfiguredBackend:
    """Fail closed until a provider, model, and budget are configured."""

    def run(self, request: AgentRequest) -> AgentResponse:
        raise RuntimeError(
            "Model-backed execution is disabled. Configure configs/agent_runtime.yaml "
            "with an approved provider, model, and budget before running it."
        )


class OpenAIResponsesBackend:
    """OpenAI Responses API backend with environment-based authentication."""

    def __init__(self, model: str, client: Any | None = None):
        if client is None:
            try:
                from openai import OpenAI
            except ImportError as error:
                raise RuntimeError("Install the optional 'openai' dependency to enable the OpenAI backend") from error
            client = OpenAI()
        self.model = model
        self.client = client

    def run(self, request: AgentRequest) -> AgentResponse:
        response = self.client.responses.create(model=self.model, input=request.prompt)
        return AgentResponse(
            text=response.output_text,
            claims=[],
            evidence_references=list(request.evidence.get("source_paths", [])),
            backend=f"openai-responses:{self.model}",
            usage=getattr(response, "usage", {}) or {},
        )


class OllamaChatBackend:
    """Ollama chat backend using the local HTTP API."""

    def __init__(
        self,
        model: str,
        endpoint: str = "http://localhost:11434",
        max_tokens: int | None = None,
        opener: Any = urllib_request.urlopen,
        timeout_seconds: int = 120,
    ):
        self.model = model
        self.endpoint = endpoint.rstrip("/")
        self.max_tokens = max_tokens
        self.opener = opener
        self.timeout_seconds = timeout_seconds

    def run(self, request: AgentRequest) -> AgentResponse:
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": request.prompt}],
            "think": False,
            "stream": False,
        }
        if self.max_tokens is not None:
            payload["options"] = {"num_predict": self.max_tokens, "temperature": 0}
        http_request = urllib_request.Request(
            f"{self.endpoint}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.opener(http_request, timeout=self.timeout_seconds) as response:
            data = json.loads(response.read().decode("utf-8"))
        return AgentResponse(
            text=data["message"]["content"],
            claims=[],
            evidence_references=list(request.evidence.get("source_paths", [])),
            backend=f"ollama:{self.model}",
            usage={"prompt_eval_count": data.get("prompt_eval_count"), "eval_count": data.get("eval_count")},
        )


def load_runtime_config(path: str | Path) -> dict[str, Any]:
    """Load model runtime configuration without creating a provider client."""
    with Path(path).open(encoding="utf-8") as stream:
        return yaml.safe_load(stream) or {}


def create_backend(config: dict[str, Any]) -> AgentBackend:
    """Return a fail-closed backend until a real provider adapter is approved."""
    if config.get("enabled") is not True:
        return UnconfiguredBackend()
    if config.get("provider") == "ollama":
        model = config.get("model")
        if not model or str(model).startswith("pending_"):
            raise RuntimeError("Choose a concrete Ollama model before enabling the runtime")
        budget = config.get("budget", {})
        return OllamaChatBackend(
            model,
            config.get("endpoint", "http://localhost:11434"),
            budget.get("max_tokens"),
            timeout_seconds=int(budget.get("timeout_seconds", 120)),
        )
    if config.get("provider") != "openai":
        raise NotImplementedError(f"No provider adapter is installed for {config.get('provider')!r}")
    model = config.get("model")
    if not model or str(model).startswith("pending_"):
        raise RuntimeError("Choose a concrete OpenAI model before enabling the runtime")
    return OpenAIResponsesBackend(model)
