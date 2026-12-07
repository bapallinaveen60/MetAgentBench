"""Run one non-scientific local Ollama backend smoke test."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.model_runtime import AgentRequest, create_backend


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "configs" / "agent_runtime.yaml"
RUN_ROOT = PROJECT_ROOT / "data" / "runs" / f"ollama-smoke-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"


def main() -> None:
    config = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
    backend = create_backend(config)
    response = backend.run(AgentRequest(
        task_id="RUNTIME-SMOKE",
        prompt="Reply with exactly: MetAgentBench local Ollama backend is operational.",
        evidence={"source_paths": []},
    ))
    RUN_ROOT.mkdir(parents=True, exist_ok=True)
    report = {
        "status": "passed",
        "backend": response.backend,
        "response_text": response.text,
        "usage": response.usage,
        "scientific_experiment": False,
    }
    (RUN_ROOT / "smoke_test.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
