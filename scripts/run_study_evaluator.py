"""Generate candidate evidence artifacts and pending review gates for all 25 study tasks."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.pilot_checks import evaluate_instance
from metagentbench.review import pending_review, promotion_status, validate_review
from metagentbench.runner import load_pilot


PROJECT_ROOT = Path(__file__).resolve().parents[1]
STUDY_PATH = PROJECT_ROOT / "benchmark" / "study_instances.yaml"
OUTPUT_ROOT = PROJECT_ROOT / "data" / "catalog" / "study_reference"
REVIEW_ROOT = OUTPUT_ROOT / "reviews"


def main() -> None:
    study = load_pilot(STUDY_PATH)
    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    REVIEW_ROOT.mkdir(parents=True, exist_ok=True)

    evaluations = []
    review_records = []
    for instance in study["instances"]:
        evaluation = evaluate_instance(instance, PROJECT_ROOT)
        candidate_path = OUTPUT_ROOT / f"{instance['instance_id']}.json"
        candidate_path.write_text(json.dumps(evaluation, indent=2) + "\n", encoding="utf-8")
        evaluations.append(evaluation)

        review_path = REVIEW_ROOT / f"{instance['instance_id']}.json"
        if review_path.exists():
            review = json.loads(review_path.read_text(encoding="utf-8"))
        else:
            review = pending_review(instance["instance_id"], list(instance["review_checks"]))
            review_path.write_text(json.dumps(review, indent=2) + "\n", encoding="utf-8")

        review_records.append(
            {
                "instance_id": instance["instance_id"],
                "task_id": instance["task_id"],
                "candidate": str(candidate_path),
                "review": review,
                "validation_errors": validate_review(review),
                "promotion_status": promotion_status(review),
            }
        )

    approved_count = sum(item["promotion_status"] == "approved_for_reference_promotion" for item in review_records)
    all_approved = bool(review_records) and approved_count == len(review_records)
    summary = {
        "study_version": study["study_version"],
        "instance_count": len(evaluations),
        "automated_checks_passed": sum(item["automated_check"]["valid"] for item in evaluations),
        "human_review_status": "approved" if all_approved else "pending",
        "reference_status": "approved_for_reference_promotion" if all_approved else "candidate_pending_human_review",
    }
    (OUTPUT_ROOT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    gate = {
        "candidate_count": len(review_records),
        "approved_count": approved_count,
        "status": "approved_for_reference_promotion" if all_approved else "blocked_pending_human_review",
        "reviews": review_records,
    }
    (OUTPUT_ROOT / "review_gate.json").write_text(json.dumps(gate, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"summary": summary, "review_gate_status": gate["status"], "approved_count": approved_count}, indent=2))


if __name__ == "__main__":
    main()
