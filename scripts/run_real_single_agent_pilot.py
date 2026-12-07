"""Run the real qwen3:8b single-agent arm across the five pilot tasks."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.model_runtime import AgentRequest, create_backend, load_runtime_config
from metagentbench.runner import load_pilot


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "configs" / "agent_runtime.yaml"
PILOT_PATH = PROJECT_ROOT / "benchmark" / "pilot_instances.yaml"
REFERENCE_ROOT = PROJECT_ROOT / "data" / "catalog" / "pilot_reference"
RUN_ROOT = PROJECT_ROOT / "data" / "runs" / f"real-single-agent-pilot-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"


PROMPT_INSTRUCTIONS = {
    "DD-01": "Create a concise dataset catalog with source roles, observed file facts, limitations, and deferred checks. Do not call a file training data unless the evidence explicitly supports that role.",
    "PP-02": "Summarize ignored-label and patch-quality validation, including split counts and consistency risks. Treat -99 appearing in both splits as expected masking, not a risk by itself.",
    "DF-01": "Compare x_A and x_B as paired input representations, schemas, overlap checks, and descriptive baseline evidence. They are inputs, not model outputs; make no causal claims.",
    "SA-02": "Describe label distributions using the verified mapping, excluding -99 from class metrics. Use exact decimal fractions from evidence and report imbalance limitations.",
    "SV-03": "Audit provenance completeness, report presence, deferred checksums, and reproducibility risks. Mention evidence of deferred checksums when supplied.",
}


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def build_context(task_id: str, instance_id: str) -> tuple[dict, list[str]]:
    candidate_path = REFERENCE_ROOT / f"{instance_id}.json"
    candidate = load_json(candidate_path)
    context = {"candidate_check": candidate["automated_check"]}
    source_paths = [str(candidate_path)]
    if task_id == "DD-01":
        context["dataset_profile"] = yaml.safe_load((PROJECT_ROOT / "configs" / "datasets.yaml").read_text(encoding="utf-8"))["sources"]
        source_paths.append(str(PROJECT_ROOT / "configs" / "datasets.yaml"))
    elif task_id == "PP-02":
        label_audit = load_json(PROJECT_ROOT / "data" / "catalog" / "label_audit.json")
        input_validation = load_json(PROJECT_ROOT / "data" / "catalog" / "input_validation.json")
        context["label_audit"] = {key: {field: label_audit[key][field] for field in ["unique_values", "ignored_fraction", "valid_pixels"]} for key in ["train", "test"]}
        context["input_validation"] = {"manifest": input_validation["corrected_manifest"], "scene_overlap_count": len(input_validation["paired_npz"]["scene_overlap"]), "patch_overlap_count": len(input_validation["paired_npz"]["patch_overlap"])}
        source_paths.extend([str(PROJECT_ROOT / "data" / "catalog" / "label_audit.json"), str(PROJECT_ROOT / "data" / "catalog" / "input_validation.json")])
    elif task_id == "DF-01":
        input_validation = load_json(PROJECT_ROOT / "data" / "catalog" / "input_validation.json")
        input_baseline = load_json(PROJECT_ROOT / "data" / "catalog" / "input_baseline.json")
        context["input_validation"] = {"paired_valid": input_validation["valid"], "scene_overlap_count": len(input_validation["paired_npz"]["scene_overlap"]), "patch_overlap_count": len(input_validation["paired_npz"]["patch_overlap"])}
        context["input_baseline"] = {model: {task: input_baseline["models"][model][task]["metrics"] for task in input_baseline["models"][model]} for model in ["A", "B"]}
        source_paths.extend([str(PROJECT_ROOT / "data" / "catalog" / "input_validation.json"), str(PROJECT_ROOT / "data" / "catalog" / "input_baseline.json")])
    elif task_id == "SA-02":
        label_audit = load_json(PROJECT_ROOT / "data" / "catalog" / "label_audit.json")
        majority_baseline = load_json(PROJECT_ROOT / "data" / "catalog" / "majority_baseline.json")
        context["label_audit"] = {"distribution": label_audit["class_distribution_comparison"], "ignored_fraction": {key: label_audit[key]["ignored_fraction"] for key in ["train", "test"]}}
        context["majority_baseline"] = {task: majority_baseline["results"][task]["metrics"] for task in majority_baseline["results"]}
        context["label_semantics"] = yaml.safe_load((PROJECT_ROOT / "configs" / "datasets.yaml").read_text(encoding="utf-8"))["label_semantics"]["packed_values"]
        source_paths.extend([str(PROJECT_ROOT / "data" / "catalog" / "label_audit.json"), str(PROJECT_ROOT / "data" / "catalog" / "majority_baseline.json"), str(PROJECT_ROOT / "configs" / "datasets.yaml")])
    else:
        dataset_config = yaml.safe_load((PROJECT_ROOT / "configs" / "datasets.yaml").read_text(encoding="utf-8"))["evaluation_policy"]
        report_names = ["dataset_audit.json", "input_validation.json", "label_audit.json", "majority_baseline.json", "input_baseline.json"]
        context["dataset_config"] = dataset_config
        context["reports"] = {name: {"exists": (PROJECT_ROOT / "data" / "catalog" / name).exists()} for name in report_names}
        source_paths.append(str(PROJECT_ROOT / "configs" / "datasets.yaml"))
        source_paths.extend(str(PROJECT_ROOT / "data" / "catalog" / name) for name in context["reports"])
    return context, source_paths


def run_task(backend, instance: dict) -> dict:
    instance_id = instance["instance_id"]
    task_id = instance["task_id"]
    context, source_paths = build_context(task_id, instance_id)
    prompt = (
        f"You are the single-agent analyst for {instance['instance_id']}. "
        f"{PROMPT_INSTRUCTIONS[task_id]}\n"
        "Use only the supplied evidence context. Cite the relevant source path after factual bullets. "
        "Do not invent facts, coverage, units, dates, scientific conclusions, or ground truth. "
        "State when evidence is unavailable. Keep the answer under 320 tokens.\n"
        f"Evidence context: {json.dumps(context)}"
    )
    response = backend.run(AgentRequest(task_id=instance_id, prompt=prompt, evidence={"source_paths": source_paths}))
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
