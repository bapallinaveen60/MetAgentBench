from pathlib import Path

import yaml


def test_ollama_runtime_is_configured_for_local_smoke_test():
    config = yaml.safe_load((Path(__file__).parents[1] / "configs" / "agent_runtime.yaml").read_text(encoding="utf-8"))
    assert config["enabled"] is True
    assert config["provider"] == "ollama"
    assert config["model"] == "qwen3:8b"
    assert config["budget"]["max_requests"] == 5
