"""Build a human-readable review packet for all 25 candidate study tasks."""

import json
from pathlib import Path

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
STUDY_PATH = PROJECT_ROOT / "benchmark" / "study_instances.yaml"
REFERENCE_ROOT = PROJECT_ROOT / "data" / "catalog" / "study_reference"
OUTPUT_PATH = PROJECT_ROOT / "docs" / "STUDY_REVIEW_PACKET.md"


def build_study_packet() -> str:
    gate = json.loads((REFERENCE_ROOT / "review_gate.json").read_text(encoding="utf-8"))
    study = yaml.safe_load(STUDY_PATH.read_text(encoding="utf-8")) or {}
    instances = {item["instance_id"]: item for item in study.get("instances", [])}
    lines = [
        "# Study review packet (25 tasks)",
        "",
        "This packet covers all 25 candidate study task checks and recorded human-review statuses. "
        "No task may be treated as benchmark ground truth or used for inferential 25-task testing while its review gate remains blocked.",
        "",
        f"- Candidate instances: {gate['candidate_count']}",
        f"- Approved instances: {gate['approved_count']}",
        f"- Current gate status: `{gate['status']}`",
        "- Split-boundary policy: `Option A approved` (full 347-scene test split + `>72h`-buffered sensitivity subset)",
        "",
        "## Review protocol",
        "",
        "For each instance, inspect the candidate JSON and the corresponding review JSON under "
        "`data/catalog/study_reference/reviews/`. Set `status` to `approved`, provide `reviewer` and `reviewed_at`, "
        "and mark every item in `review_checks` as `true` only after verifying evidence quality, artifact contracts, and scientific safeguards.",
        "",
    ]
    for item in gate["reviews"]:
        inst_id = item["instance_id"]
        candidate = json.loads(Path(item["candidate"]).read_text(encoding="utf-8"))
        inst = instances.get(inst_id, {})
        automated = candidate["automated_check"]
        decision = "approved" if item["promotion_status"] == "approved_for_reference_promotion" else "pending"
        reviewer = item["review"].get("reviewer") or "not assigned"
        review_file = REFERENCE_ROOT / "reviews" / f"{inst_id}.json"
        lines.extend(
            [
                f"## {inst_id}: {inst.get('title', '')}".rstrip(": "),
                "",
                f"- Task: `{candidate['task_id']}`",
                f"- Candidate artifact: `{Path(item['candidate']).as_posix()}`",
                f"- Review record: `{review_file.as_posix()}`",
                f"- Required deliverables: {', '.join(f'`{a}`' for a in inst.get('required_artifacts', []))}",
                f"- Automated check: `{automated['valid']}`",
                f"- Promotion status: `{item['promotion_status']}`",
                "- Review checks required:",
                *[f"  - `{check}`" for check in inst.get("review_checks", [])],
                f"- Current reviewer: {reviewer}",
                f"- Current decision: {decision}",
                "",
            ]
        )
    lines.extend(
        [
            "## Blocking conditions",
            "",
            "The 25-task study runner and inferential evaluation remain blocked until `approved_count == 25` "
            "and `review_gate.json` reaches `approved_for_reference_promotion`. Existing deterministic baselines "
            "and five-task pilot outputs remain descriptive only.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    OUTPUT_PATH.write_text(build_study_packet(), encoding="utf-8")
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()
