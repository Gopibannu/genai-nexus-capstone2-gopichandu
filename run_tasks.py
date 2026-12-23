"""Batch task runner executed by data/score.py and eval/evaluate.py."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from agent.core import respond


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: python run_tasks.py <tasks.json> <results.json>", file=sys.stderr)
        return 1

    tasks_path = Path(sys.argv[1])
    results_path = Path(sys.argv[2])

    tasks = json.loads(tasks_path.read_text(encoding="utf-8"))
    results = []
    for task in tasks:
        task_id = str(task["id"])
        replies = []
        for msg in task["messages"]:
            reply = respond(task_id, msg["user"], msg["text"])
            replies.append(reply)
        results.append({"id": task_id, "replies": replies})

    results_path.parent.mkdir(parents=True, exist_ok=True)
    results_path.write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
