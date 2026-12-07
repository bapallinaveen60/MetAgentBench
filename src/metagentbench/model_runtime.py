"""Provider-neutral contract for model-backed agent execution."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import yaml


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


def load_runtime_config(path: str | Path) -> dict[str, Any]:
    """Load model runtime configuration without creating a provider client."""
    with Path(path).open(encoding="utf-8") as stream:
        return yaml.safe_load(stream) or {}


def create_backend(config: dict[str, Any]) -> AgentBackend:
    """Return a fail-closed backend until a real provider adapter is approved."""
    if config.get("enabled") is not True:
        return UnconfiguredBackend()
    if config.get("provider") != "openai":
        raise NotImplementedError(f"No provider adapter is installed for {config.get('provider')!r}")
    model = config.get("model")
    if not model or str(model).startswith("pending_"):
        raise RuntimeError("Choose a concrete OpenAI model before enabling the runtime")
    return OpenAIResponsesBackend(model)
