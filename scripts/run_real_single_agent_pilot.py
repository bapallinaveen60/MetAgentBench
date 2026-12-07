"""Run the real qwen3:8b single-agent arm across the five pilot tasks."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.model_runtime import AgentRequest, create_backend, load_runtime_config
from metagentbench.runner import load_pilot


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "configs" / "agent_runtime.yaml"
PILOT_PATH = PROJECT_ROOT / "benchmark" / "pilot_instances.yaml"
REFERENCE_ROOT = PROJECT_ROOT / "data" / "catalog" / "pilot_reference"
RUN_ROOT = PROJECT_ROOT / "data" / "runs" / f"real-single-agent-pilot-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"


PROMPT_INSTRUCTIONS = {
    "DD-01": "Create a concise dataset catalog with source roles, observed file facts, limitations, and deferred checks.",
    "PP-02": "Summarize ignored-label and patch-quality validation, including split counts and consistency risks.",
    "DF-01": "Compare x_A and x_B pairing evidence, schemas, overlap checks, and descriptive baseline evidence without causal claims.",
    "SA-02": "Describe label distributions using the verified mapping, excluding -99 from class metrics and reporting imbalance limitations.",
    "SV-03": "Audit provenance completeness, report presence, deferred checksums, and reproducibility risks.",
}


def run_task(backend, instance: dict) -> dict:
    instance_id = instance["instance_id"]
    task_id = instance["task_id"]
    evidence_path = REFERENCE_ROOT / f"{instance['instance_id']}.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    prompt = (
        f"You are the single-agent analyst for {instance['instance_id']}. "
        f"{PROMPT_INSTRUCTIONS[task_id]}\n"
        "Use only the supplied evidence JSON. Cite the evidence path after factual bullets. "
        "Do not invent facts, coverage, units, dates, scientific conclusions, or ground truth. "
        "State when evidence is unavailable. Keep the answer under 220 tokens.\n"
        f"Evidence path: {evidence_path}\n"
        f"Evidence JSON: {json.dumps(evidence['automated_check']['evidence'])}"
    )
    response = backend.run(AgentRequest(task_id=instance_id, prompt=prompt, evidence={"source_paths": [str(evidence_path)]}))
    return {
        "instance_id": instance_id,
        "task_id": task_id,
        "mode": "real_local_model",
        "backend": response.backend,
        "response_text": response.text,
        "evidence_references": response.evidence_references,
        "usage": response.usage,
        "review_status": "pending",
        "ground_truth_status": "pending",
        "scientific_claims_approved": False,
    }


def main() -> None:
    config = load_runtime_config(CONFIG_PATH)
    backend = create_backend(config)
    pilot = load_pilot(PILOT_PATH)
    RUN_ROOT.mkdir(parents=True, exist_ok=True)
    results = []
    for instance in pilot["instances"]:
        result = run_task(backend, instance)
        task_root = RUN_ROOT / result["instance_id"]
        task_root.mkdir(parents=True, exist_ok=True)
        (task_root / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        results.append(result)
    summary = {
        "run_root": str(RUN_ROOT),
        "task_count": len(results),
        "backend": results[0]["backend"] if results else None,
        "review_status": "pending",
        "ground_truth_status": "pending",
        "scientific_experiments_claimed": False,
        "usage": {
            "prompt_eval_count": sum(result["usage"].get("prompt_eval_count", 0) or 0 for result in results),
            "eval_count": sum(result["usage"].get("eval_count", 0) or 0 for result in results),
        },
    }
    (RUN_ROOT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
