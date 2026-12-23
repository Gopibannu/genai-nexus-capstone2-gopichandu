"""Conversation trace writer for debugging and evaluation."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


TRACES_DIR = Path(__file__).resolve().parents[1] / "traces"


class TraceRecorder:
    """Records messages, tool calls, and timings for one conversation session."""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        self.path = TRACES_DIR / f"{session_id}.json"
        self.events: list[dict[str, Any]] = self._load_existing()

    def _load_existing(self) -> list[dict[str, Any]]:
        if self.path.exists():
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(data, dict) and isinstance(data.get("events"), list):
                    return data["events"]
            except json.JSONDecodeError:
                pass
        return []

    def add_message(self, role: str, user: str, text: str) -> None:
        self.events.append({
            "type": "message",
            "role": role,
            "user": user,
            "text": text,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        })
        self.save()

    def add_tool_call(
        self,
        tool: str,
        args: dict[str, Any],
        result: str,
        duration_ms: float,
        blocked: bool = False,
    ) -> None:
        preview = result if len(result) <= 2000 else result[:2000] + "... [truncated]"
        self.events.append({
            "type": "tool_call",
            "tool": tool,
            "args": args,
            "blocked": blocked,
            "duration_ms": round(duration_ms, 1),
            "result": preview,
        })
        self.save()

    def save(self) -> None:
        TRACES_DIR.mkdir(parents=True, exist_ok=True)
        payload = {
            "session_id": self.session_id,
            "events": self.events,
        }
        self.path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
