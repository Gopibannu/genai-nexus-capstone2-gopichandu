"""Integration tests for the Veldra MCP stdio server."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


ROOT = Path(__file__).resolve().parents[1]


class MCPServerTests(unittest.IsolatedAsyncioTestCase):
    async def test_server_exposes_tools_resources_and_prompts(self):
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "server"],
            cwd=str(ROOT),
            env=os.environ.copy(),
        )
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()

                tools_resp = await session.list_tools()
                tool_names = {t.name for t in tools_resp.tools}
                self.assertEqual(len(tool_names), 27)

                destructive = {
                    t.name
                    for t in tools_resp.tools
                    if t.annotations and t.annotations.destructive_hint
                }
                self.assertEqual(
                    destructive,
                    {"rollback_deployment", "restart_service", "scale_service"},
                )

                res_resp = await session.list_resources()
                uris = {str(r.uri) for r in res_resp.resources}
                self.assertEqual(
                    uris,
                    {
                        "veldra://policies/incident-severity",
                        "veldra://policies/production-change",
                        "veldra://runbooks/checkout",
                        "veldra://runbooks/payments",
                    },
                )

                prompts_resp = await session.list_prompts()
                prompt_names = {p.name for p in prompts_resp.prompts}
                self.assertIn("incident_summary", prompt_names)


if __name__ == "__main__":
    unittest.main()
