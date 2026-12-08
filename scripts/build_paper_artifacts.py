"""Generate reproducible IEEE SPACE 2027 tables and figures from catalog JSON outputs."""

from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from metagentbench.paper_artifacts import build_all_paper_artifacts


def main() -> int:
    summary = build_all_paper_artifacts(ROOT)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
