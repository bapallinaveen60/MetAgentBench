"""Run one real local-model pilot task with qwen3:8b."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.model_runtime import AgentRequest, create_backend, load_runtime_config


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "configs" / "agent_runtime.yaml"
EVIDENCE_PATH = PROJECT_ROOT / "data" / "catalog" / "pilot_reference" / "PILOT-DD-01.json"
RUN_ROOT = PROJECT_ROOT / "data" / "runs" / f"real-single-agent-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"


def main() -> None:
    config = load_runtime_config(CONFIG_PATH)
    evidence = json.loads(EVIDENCE_PATH.read_text(encoding="utf-8"))
    backend = create_backend(config)
    prompt = """You are the dataset-discovery agent for PILOT-DD-01.
Return at most 4 bullets: source role, observed file fact, limitation, and deferred check.
Use only these facts; cite the supplied evidence path after each bullet.
Do not invent coverage, units, dates, product semantics, or scientific conclusions.
Evidence path: """ + str(EVIDENCE_PATH) + "\nEvidence: " + json.dumps(evidence["automated_check"]["evidence"])
    response = backend.run(AgentRequest(
        task_id="PILOT-DD-01",
        prompt=prompt,
        evidence={"source_paths": [str(EVIDENCE_PATH)]},
    ))
    RUN_ROOT.mkdir(parents=True, exist_ok=True)
    report = {
        "task_id": "PILOT-DD-01",
        "mode": "real_local_model",
        "backend": response.backend,
        "response_text": response.text,
        "evidence_references": response.evidence_references,
        "usage": response.usage,
        "review_status": "pending",
        "ground_truth_status": "pending",
        "scientific_claims_approved": False,
    }
    (RUN_ROOT / "result.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "run_root": str(RUN_ROOT),
        "backend": report["backend"],
        "usage": report["usage"],
        "review_status": report["review_status"],
    }, indent=2))


if __name__ == "__main__":
    main()
