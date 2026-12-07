"""Score an approved model-backed comparison run and write descriptive reports."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.scoring import build_comparison_report, render_comparison_report_markdown


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RUN_ID = "model-backed-comparison-20261207T180616Z"
DEFAULT_RUN_DIR = PROJECT_ROOT / "data" / "runs" / DEFAULT_RUN_ID
DEFAULT_PILOT_PATH = PROJECT_ROOT / "benchmark" / "pilot_instances.yaml"
DEFAULT_PROTOCOL_PATH = PROJECT_ROOT / "configs" / "experiment_protocol.yaml"
DEFAULT_REVIEW_PATH = PROJECT_ROOT / "data" / "catalog" / "model_review" / f"{DEFAULT_RUN_ID}.json"
DEFAULT_JSON_OUT = PROJECT_ROOT / "data" / "catalog" / "model_backed_comparison_report.json"
DEFAULT_MD_OUT = PROJECT_ROOT / "docs" / "MODEL_BACKED_COMPARISON_REPORT.md"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=DEFAULT_RUN_DIR)
    parser.add_argument("--pilot-path", type=Path, default=DEFAULT_PILOT_PATH)
    parser.add_argument("--protocol-path", type=Path, default=DEFAULT_PROTOCOL_PATH)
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

    report = build_comparison_report(
        run_root=run_dir,
        pilot_path=args.pilot_path,
        review_path=review_path,
        protocol_path=args.protocol_path,
    )
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.md_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.md_out.write_text(render_comparison_report_markdown(report), encoding="utf-8")
    print(
        json.dumps(
            {
                "run_id": report["run_id"],
                "scored_row_count": report["scored_row_count"],
                "report_status": report["report_status"],
                "ground_truth_status": report["ground_truth_status"],
                "scientific_validity_claimed": report["scientific_validity_claimed"],
                "inferential_testing_enabled": report["inferential_testing_enabled"],
                "json_out": str(args.json_out),
                "md_out": str(args.md_out),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
