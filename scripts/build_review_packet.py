"""Build a human-readable review packet from candidate pilot artifacts."""

import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REFERENCE_ROOT = PROJECT_ROOT / "data" / "catalog" / "pilot_reference"
OUTPUT_PATH = PROJECT_ROOT / "docs" / "PILOT_REVIEW_PACKET.md"


def build_packet() -> str:
    gate = json.loads((REFERENCE_ROOT / "review_gate.json").read_text(encoding="utf-8"))
    lines = [
        "# Pilot review packet",
        "",
        "This packet contains evidence summaries and the recorded human-review decision. It does not promote any scientific experiment result to a measured outcome.",
        "",
        f"- Candidate instances: {gate['candidate_count']}",
        f"- Approved instances: {gate['approved_count']}",
        f"- Current gate status: `{gate['status']}`",
        "",
        "## Review protocol",
        "",
        "For each instance, inspect the linked candidate JSON and its source reports. Record decisions only in the corresponding review record after checking evidence quality, artifact completeness, and scientific validity.",
        "",
    ]
    for item in gate["reviews"]:
        candidate = json.loads(Path(item["candidate"]).read_text(encoding="utf-8"))
        automated = candidate["automated_check"]
        decision = "approved" if item["promotion_status"] == "approved_for_reference_promotion" else "pending"
        reviewer = item["review"].get("reviewer") or "not assigned"
        lines.extend([
            f"## {item['instance_id']}",
            "",
            f"- Task: `{candidate['task_id']}`",
            f"- Candidate artifact: `{Path(item['candidate']).as_posix()}`",
            f"- Automated check: `{automated['valid']}`",
            f"- Promotion status: `{item['promotion_status']}`",
            "- Reviewer decisions required:",
            "  - Evidence quality: Does each substantive statement have an appropriate source?",
            "  - Artifact completeness: Are all required outputs present and readable?",
            "  - Scientific validity: Are units, labels, masks, uncertainty, and limitations handled correctly?",
            f"- Current reviewer: {reviewer}",
            f"- Current decision: {decision}",
            "",
        ])
    lines.extend([
        "## Blocking conditions",
        "",
        "No candidate may be promoted while reviewer identity, review timestamp, and all review criteria are missing or false. Existing baseline measurements remain evidence summaries and are not ground truth.",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    OUTPUT_PATH.write_text(build_packet(), encoding="utf-8")
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()
