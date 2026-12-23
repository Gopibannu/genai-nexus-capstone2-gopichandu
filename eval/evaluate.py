"""Evaluate the agent on our custom 10-task test set (eval/test_set.json)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCORE_PY = ROOT / "data" / "score.py"
TEST_SET = ROOT / "eval" / "test_set.json"


def main() -> int:
    if not SCORE_PY.exists():
        print(f"Missing {SCORE_PY}. Make sure the Veldra pack is in data/.", file=sys.stderr)
        return 1

    cmd = [sys.executable, str(SCORE_PY), "--tasks", str(TEST_SET), *sys.argv[1:]]
    proc = subprocess.run(cmd, cwd=str(ROOT))
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
