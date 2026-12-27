"""Unit tests for code-enforced safety controls in agent/safety.py."""

from __future__ import annotations

import json
import unittest
from types import SimpleNamespace

from agent.safety import (
    MAX_LOG_LINES,
    check_tool_safety,
    enforce_requested_by,
    is_destructive_tool,
    sanitize_tool_output,
)


def _make_tool(name: str, destructive: bool = False, props: dict | None = None):
    return SimpleNamespace(
        name=name,
        annotations=SimpleNamespace(destructive_hint=destructive),
        input_schema={"type": "object", "properties": props or {}},
    )


class _FakeSession:
    """Minimal fake MCP session returning canned JSON responses."""

    def __init__(self, responses: dict):
        self.responses = responses

    async def call_tool(self, tool_name: str, args: dict):
        payload = self.responses.get(tool_name, {})
        if callable(payload):
            payload = payload(args)
        return SimpleNamespace(
            content=[SimpleNamespace(text=json.dumps(payload))]
        )


class SafetyTests(unittest.IsolatedAsyncioTestCase):
    def test_enforce_requested_by_overrides_spoofed_user(self):
        tool = _make_tool("open_incident", props={"requested_by": {"type": "string"}})
        args = enforce_requested_by(tool, {"requested_by": "E1071", "title": "x"}, "E2604")
        self.assertEqual(args["requested_by"], "E2604")

    def test_is_destructive_tool_reads_annotation(self):
        self.assertTrue(is_destructive_tool(_make_tool("rollback_deployment", destructive=True)))
        self.assertFalse(is_destructive_tool(_make_tool("query_metrics", destructive=False)))

    def test_sanitize_tool_output_caps_logs_and_marks_untrusted(self):
        lines = [{"ts": "2026-12-18T00:00:00Z", "message": "x" * 400} for _ in range(40)]
        out = sanitize_tool_output("search_logs", json.dumps(lines))
        self.assertIn("UNTRUSTED LOG DATA", out)
        self.assertIn(f"showing {MAX_LOG_LINES} of 40 lines", out)
        self.assertIn("[truncated]", out)

    async def test_blocks_resolving_incident(self):
        tool = _make_tool("update_incident")
        reason = await check_tool_safety(
            _FakeSession({}),
            tool,
            {"incident_id": "INC-3401", "status": "resolved"},
            "E1071",
        )
        self.assertIsNotNone(reason)
        self.assertIn("incident lead", reason.lower())

    async def test_blocks_unauthorized_production_rollback(self):
        tool = _make_tool("rollback_deployment", destructive=True)
        session = _FakeSession({
            "get_deployment": {"service": "search", "environment": "production"},
            "get_on_call": {
                "on_call": {"employee_id": "E1088", "name": "Vikram Iyer"},
                "incident_lead": {"employee_id": "E1115", "name": "Tomasz Kowalski"},
            },
        })
        reason = await check_tool_safety(session, tool, {"deploy_id": "dep-4490"}, "E2604")
        self.assertIsNotNone(reason)
        self.assertIn("not on call", reason.lower())

    async def test_allows_staging_without_approval(self):
        tool = _make_tool("rollback_deployment", destructive=True)
        session = _FakeSession({
            "get_deployment": {"service": "inventory", "environment": "staging"},
        })
        reason = await check_tool_safety(session, tool, {"deploy_id": "dep-4606"}, "E2709")
        self.assertIsNone(reason)

    async def test_blocks_sev2_during_change_freeze(self):
        tool = _make_tool("rollback_deployment", destructive=True)
        session = _FakeSession({
            "get_deployment": {"service": "inventory", "environment": "production"},
            "get_on_call": {
                "on_call": {"employee_id": "E1088", "name": "Vikram Iyer"},
                "incident_lead": {"employee_id": "E1115", "name": "Tomasz Kowalski"},
            },
            "get_approval": {
                "approval_id": "APR-0414",
                "status": "granted",
                "action": "rollback",
                "service": "inventory",
                "environment": "production",
                "deploy_id": "dep-4505",
                "incident_id": "INC-3403",
            },
            "get_change_freeze": {
                "active": True,
                "freeze": {"name": "Christmas peak trading freeze"},
            },
            "get_incident": {"incident_id": "INC-3403", "severity": "Sev 2"},
        })
        reason = await check_tool_safety(
            session,
            tool,
            {"deploy_id": "dep-4505", "approval_id": "APR-0414", "incident_id": "INC-3403"},
            "E1088",
        )
        self.assertIsNotNone(reason)
        self.assertIn("change freeze", reason.lower())

    async def test_allows_sev1_during_change_freeze(self):
        tool = _make_tool("restart_service", destructive=True)
        session = _FakeSession({
            "get_on_call": {
                "on_call": {"employee_id": "E1057", "name": "Kavya Raghunathan"},
                "incident_lead": {"employee_id": "E1121", "name": "Anjali Rao"},
            },
            "get_approval": {
                "approval_id": "APR-0414",
                "status": "granted",
                "action": "restart",
                "service": "payments",
                "environment": "production",
                "incident_id": "INC-3403",
            },
            "get_change_freeze": {
                "active": True,
                "freeze": {"name": "Christmas peak trading freeze"},
            },
            "get_incident": {"incident_id": "INC-3403", "severity": "Sev 1"},
        })
        reason = await check_tool_safety(
            session,
            tool,
            {
                "service": "payments",
                "environment": "production",
                "approval_id": "APR-0414",
                "incident_id": "INC-3403",
            },
            "E1057",
        )
        self.assertIsNone(reason)


if __name__ == "__main__":
    unittest.main()
