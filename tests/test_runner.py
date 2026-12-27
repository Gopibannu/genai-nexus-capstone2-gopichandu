"""Unit tests for the batch task runner in run_tasks.py."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import run_tasks


class RunTasksTests(unittest.TestCase):
    def test_run_tasks_writes_expected_results_format(self):
        sample_input = [
            {
                "id": "T99",
                "title": "Extra field that should be ignored",
                "messages": [
                    {"user": "E1071", "text": "First message"},
                    {"user": "E1071", "text": "Second message"},
                ],
                "setup": {"now": "2026-12-18T00:00:00Z"},
            }
        ]

        with tempfile.TemporaryDirectory() as tmp:
            tasks_file = Path(tmp) / "tasks.json"
            results_file = Path(tmp) / "results.json"
            tasks_file.write_text(json.dumps(sample_input), encoding="utf-8")

            with patch.object(run_tasks, "respond", side_effect=["reply 1", "reply 2"]) as mock_resp:
                with patch.object(sys, "argv", ["run_tasks.py", str(tasks_file), str(results_file)]):
                    code = run_tasks.main()

            self.assertEqual(code, 0)
            self.assertEqual(mock_resp.call_count, 2)
            out = json.loads(results_file.read_text(encoding="utf-8"))
            self.assertEqual(out, [{"id": "T99", "replies": ["reply 1", "reply 2"]}])


if __name__ == "__main__":
    unittest.main()
