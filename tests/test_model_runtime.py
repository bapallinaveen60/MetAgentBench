from pathlib import Path

import pytest
import yaml

from metagentbench.model_runtime import AgentRequest, UnconfiguredBackend, create_backend


def test_runtime_is_disabled_by_default():
    config = yaml.safe_load((Path(__file__).parents[1] / "configs" / "agent_runtime.yaml").read_text(encoding="utf-8"))
    backend = create_backend(config)
    assert isinstance(backend, UnconfiguredBackend)
    with pytest.raises(RuntimeError, match="disabled"):
        backend.run(AgentRequest(task_id="DD-01", prompt="test"))
