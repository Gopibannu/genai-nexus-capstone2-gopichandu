"""Unit tests for conversation trace recording in agent/trace.py."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent import trace as trace_mod


class TraceRecorderTests(unittest.TestCase):
    def test_records_messages_and_tool_calls(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(trace_mod, "TRACES_DIR", Path(tmp)):
                rec = trace_mod.TraceRecorder("unit-session-1")
                rec.add_message("user", "E1071", "Check ALT-7811")
                rec.add_tool_call(
                    tool="get_alert",
                    args={"alert_id": "ALT-7811"},
                    result="x" * 2500,
                    duration_ms=12.34,
                    blocked=False,
                )
                rec.add_message("assistant", "E1071", "Done.")

                saved = json.loads((Path(tmp) / "unit-session-1.json").read_text(encoding="utf-8"))
                self.assertEqual(saved["session_id"], "unit-session-1")
                self.assertEqual(len(saved["events"]), 3)
                tool_ev = saved["events"][1]
                self.assertEqual(tool_ev["tool"], "get_alert")
                self.assertFalse(tool_ev["blocked"])
                self.assertEqual(tool_ev["duration_ms"], 12.3)
                self.assertTrue(tool_ev["result"].endswith("... [truncated]"))


if __name__ == "__main__":
    unittest.main()
