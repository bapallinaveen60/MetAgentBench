"""Score an approved 25-task study run and evaluate the inferential protocol."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.provenance import validate_run_provenance
from metagentbench.scoring import build_comparison_report, render_comparison_report_markdown
from metagentbench.stats import evaluate_inferential_comparison


PROJECT_ROOT = Path(__file__).resolve().parents[1]
STUDY_PATH = PROJECT_ROOT / "benchmark" / "study_instances.yaml"
PROTOCOL_PATH = PROJECT_ROOT / "configs" / "experiment_protocol.yaml"
DATASETS_PATH = PROJECT_ROOT / "configs" / "datasets.yaml"
GATE_PATH = PROJECT_ROOT / "data" / "catalog" / "study_reference" / "review_gate.json"
DEFAULT_JSON_OUT = PROJECT_ROOT / "data" / "catalog" / "study_comparison_report.json"
DEFAULT_MD_OUT = PROJECT_ROOT / "docs" / "STUDY_COMPARISON_REPORT.md"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--study-path", type=Path, default=STUDY_PATH)
    parser.add_argument("--protocol-path", type=Path, default=PROTOCOL_PATH)
    parser.add_argument("--datasets-path", type=Path, default=DATASETS_PATH)
    parser.add_argument("--gate-path", type=Path, default=GATE_PATH)
    parser.add_argument("--review-path", type=Path, default=None)
    parser.add_argument("--json-out", type=Path, default=DEFAULT_JSON_OUT)
    parser.add_argument("--md-out", type=Path, default=DEFAULT_MD_OUT)
    parser.add_argument("--allow-unapproved", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_dir = args.run_dir.resolve()
    if not run_dir.exists():
        raise SystemExit(f"Run directory does not exist: {run_dir}")

    review_path = args.review_path or (PROJECT_ROOT / "data" / "catalog" / "model_review" / f"{run_dir.name}.json")
    if not args.allow_unapproved:
        if not review_path.exists():
            raise SystemExit(f"Approval record missing: {review_path}")
        review = json.loads(review_path.read_text(encoding="utf-8"))
        if review.get("status") != "approved_for_scoring":
            raise SystemExit(f"Run {run_dir.name} is not approved_for_scoring (status={review.get('status')!r})")

    gate_status = None
    if args.gate_path.exists():
        gate_status = json.loads(args.gate_path.read_text(encoding="utf-8")).get("status")

    report = build_comparison_report(
        run_root=run_dir,
        pilot_path=args.study_path,
        review_path=review_path,
        protocol_path=args.protocol_path,
    )
    provenance = validate_run_provenance(
        run_root=run_dir,
        pilot_path=args.study_path,
        datasets_config_path=args.datasets_path,
    )
    inferential = evaluate_inferential_comparison(report, reference_gate_status=gate_status)

    report["inferential_testing_enabled"] = bool(inferential["inferential_testing_enabled"])
    if report["inferential_testing_enabled"]:
        report["report_status"] = "study_comparison_inferential_workflow_metrics_no_scientific_claims"
    report["inferential_comparison"] = inferential
    report["provenance_validation"] = {
        "all_provenance_valid": provenance["all_provenance_valid"],
        "all_fully_replayable": provenance["all_fully_replayable"],
        "provenance_valid_count": provenance["provenance_valid_count"],
        "fully_replayable_count": provenance["fully_replayable_count"],
        "row_count": provenance["row_count"],
    }

    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.md_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.md_out.write_text(render_comparison_report_markdown(report), encoding="utf-8")
    print(
        json.dumps(
            {
                "run_id": report["run_id"],
                "scored_row_count": report["scored_row_count"],
                "inferential_testing_enabled": report["inferential_testing_enabled"],
                "inferential_status": inferential["status"],
                "all_fully_replayable": provenance["all_fully_replayable"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
