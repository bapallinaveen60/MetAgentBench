"""Check whether candidate pilot artifacts are eligible for promotion."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.review import pending_review, promotion_status, validate_review


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REFERENCE_ROOT = PROJECT_ROOT / "data" / "catalog" / "pilot_reference"
REVIEW_ROOT = REFERENCE_ROOT / "reviews"
OUTPUT_PATH = REFERENCE_ROOT / "review_gate.json"


def main() -> None:
    candidate_files = sorted(REFERENCE_ROOT.glob("PILOT-*.json"))
    review_records = []
    for candidate_path in candidate_files:
        candidate = json.loads(candidate_path.read_text(encoding="utf-8"))
        review_path = REVIEW_ROOT / f"{candidate['instance_id']}.json"
        if review_path.exists():
            review = json.loads(review_path.read_text(encoding="utf-8"))
        else:
            review = pending_review(candidate["instance_id"], ["evidence_quality", "artifact_completeness", "scientific_validity"])
        review_records.append({
            "instance_id": candidate["instance_id"],
            "candidate": str(candidate_path),
            "review": review,
            "validation_errors": validate_review(review),
            "promotion_status": promotion_status(review),
        })
    report = {
        "candidate_count": len(review_records),
        "approved_count": sum(item["promotion_status"] == "approved_for_reference_promotion" for item in review_records),
        "status": "approved_for_reference_promotion" if review_records and all(item["promotion_status"] == "approved_for_reference_promotion" for item in review_records) else "blocked_pending_human_review",
        "reviews": review_records,
    }
    OUTPUT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"candidate_count": report["candidate_count"], "status": report["status"]}, indent=2))


if __name__ == "__main__":
    main()
