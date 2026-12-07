"""Execute the pilot's automated input checks and write run contracts."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from metagentbench.runner import load_pilot, run_instance


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PILOT_PATH = PROJECT_ROOT / "benchmark" / "pilot_instances.yaml"
RUN_ROOT = PROJECT_ROOT / "data" / "runs" / f"pilot-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"


def main() -> None:
    document = load_pilot(PILOT_PATH)
    records = [run_instance(instance, RUN_ROOT) for instance in document["instances"]]
    summary = {
        "pilot_version": document["pilot_version"],
        "run_root": str(RUN_ROOT),
        "instance_count": len(records),
        "ready_for_agent": sum(record["status"] == "ready_for_agent" for record in records),
        "blocked": sum(record["status"] != "ready_for_agent" for record in records),
        "human_review_status": "pending",
    }
    (RUN_ROOT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    if summary["blocked"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
