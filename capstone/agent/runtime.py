"""Bounded tool runtime for enterprise agent learning exercises."""
from __future__ import annotations
import json
import re
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

_SECRET = re.compile(r"(?i)(api[_-]?key|password|secret|token)=([^\s&]+)")

def redact(value: str) -> str:
    return _SECRET.sub(r"\1=[REDACTED]", value)

@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    required: tuple[str, ...]
    properties: dict[str, type]
    handler: Callable[..., Any]
    side_effect: bool = False

class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,48}", tool.name):
            raise ValueError("Invalid tool name")
        if tool.name in self._tools:
            raise ValueError(f"Tool already registered: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool:
        if name not in self._tools:
            raise ValueError(f"Tool not allowed: {name}")
        return self._tools[name]

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._tools))

class SessionMemory:
    def __init__(self, path: str = "data/agent_memory.sqlite3") -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS memory (
            session_id TEXT NOT NULL, item TEXT NOT NULL, created_at REAL NOT NULL
        )""")
        self.db.commit()

    def add(self, session_id: str, item: str) -> None:
        self.db.execute("INSERT INTO memory VALUES (?, ?, ?)",
                        (session_id, redact(item)[:2000], time.time()))
        self.db.commit()

    def get(self, session_id: str, limit: int = 20) -> list[str]:
        rows = self.db.execute(
            "SELECT item FROM memory WHERE session_id=? ORDER BY created_at DESC LIMIT ?",
            (session_id, max(1, min(limit, 100))),
        ).fetchall()
        return [row[0] for row in reversed(rows)]

    def close(self) -> None:
        self.db.close()

class AgentRuntime:
    def __init__(self, registry: ToolRegistry, max_calls: int = 5,
                 timeout_seconds: float = 15.0,
                 approval: Callable[[str, dict], bool] | None = None) -> None:
        if max_calls < 1 or timeout_seconds <= 0:
            raise ValueError("Execution limits must be positive")
        self.registry = registry
        self.max_calls = max_calls
        self.timeout_seconds = timeout_seconds
        self.approval = approval or (lambda _name, _args: False)

    def run(self, plan: list[dict], session_id: str = "demo") -> dict:
        if not isinstance(plan, list):
            raise TypeError("Plan must be a list")
        if len(plan) > self.max_calls:
            raise ValueError("Plan exceeds maximum tool-call count")
        started = time.monotonic()
        trace: list[dict] = []
        outputs: list[dict] = []
        for step in plan:
            if time.monotonic() - started > self.timeout_seconds:
                trace.append({"decision": "stopped", "reason": "time_budget_exceeded"})
                break
            if not isinstance(step, dict) or set(step) != {"tool", "arguments"}:
                raise ValueError("Each step must contain exactly tool and arguments")
            tool = self.registry.get(step["tool"])
            args = step["arguments"]
            if not isinstance(args, dict):
                raise TypeError("Tool arguments must be an object")
            allowed = set(tool.properties)
            if set(args) - allowed:
                raise ValueError("Unknown tool arguments")
            missing = set(tool.required) - set(args)
            if missing:
                raise ValueError("Missing required tool arguments")
            for key, value in args.items():
                expected = tool.properties[key]
                if not isinstance(value, expected) or (expected is int and isinstance(value, bool)):
                    raise TypeError(f"Invalid type for argument: {key}")
            if tool.side_effect and not self.approval(tool.name, args):
                trace.append({"tool": tool.name, "decision": "approval_denied"})
                outputs.append({"tool": tool.name, "status": "approval_required"})
                continue
            call_started = time.monotonic()
            try:
                result = tool.handler(**args)
                outputs.append({"tool": tool.name, "status": "ok", "result": result})
                trace.append({"tool": tool.name, "decision": "executed",
                              "duration_ms": round((time.monotonic()-call_started)*1000, 2)})
            except Exception as exc:
                outputs.append({"tool": tool.name, "status": "error",
                                "error": type(exc).__name__})
                trace.append({"tool": tool.name, "decision": "failed",
                              "error": type(exc).__name__})
        return {"session_id": session_id, "outputs": outputs, "trace": trace,
                "elapsed_ms": round((time.monotonic()-started)*1000, 2)}

def json_trace(result: dict) -> str:
    """Serialize trace data; callers should avoid attaching raw user content."""
    return json.dumps(result, ensure_ascii=False, default=str)
