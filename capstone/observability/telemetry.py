"""Privacy-conscious JSONL telemetry and token-cost accounting.

Never records prompts, completions, retrieved text, credentials or raw tool arguments.
Use a protected log directory and rotate/ship logs in real deployments.
"""
from __future__ import annotations
import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

def estimate_cost(input_tokens: int, output_tokens: int,
                  input_usd_per_million: float,
                  output_usd_per_million: float) -> float:
    values = (input_tokens, output_tokens, input_usd_per_million, output_usd_per_million)
    if any(v < 0 for v in values):
        raise ValueError("Token counts and rates cannot be negative")
    return (input_tokens * input_usd_per_million +
            output_tokens * output_usd_per_million) / 1_000_000

class JsonlTelemetry:
    def __init__(self, path: str = "data/telemetry/events.jsonl") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, *, operation: str, model: str, latency_ms: float,
               status: str, input_tokens: int = 0, output_tokens: int = 0,
               estimated_cost_usd: float = 0.0, request_id: str | None = None,
               attributes: dict[str, Any] | None = None) -> dict:
        if latency_ms < 0 or input_tokens < 0 or output_tokens < 0 or estimated_cost_usd < 0:
            raise ValueError("Telemetry numeric values cannot be negative")
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "request_id": request_id or str(uuid.uuid4()),
            "operation": operation[:80],
            "model": model[:120],
            "latency_ms": round(latency_ms, 2),
            "status": status[:40],
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "estimated_cost_usd": round(estimated_cost_usd, 8),
            "attributes": attributes or {},
        }
        # Reject common sensitive payload keys; callers should only pass low-risk dimensions.
        forbidden = {"prompt", "completion", "response", "content", "document", "secret", "token", "password"}
        if forbidden.intersection(str(k).lower() for k in event["attributes"]):
            raise ValueError("Telemetry attributes must not contain content or secret fields")
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event, ensure_ascii=False) + "\\n")
        return event

def summarize(path: str) -> dict:
    file = Path(path)
    if not file.exists():
        return {"requests": 0, "errors": 0, "avg_latency_ms": 0.0,
                "input_tokens": 0, "output_tokens": 0, "estimated_cost_usd": 0.0}
    events = [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines() if line.strip()]
    n = len(events)
    return {
        "requests": n,
        "errors": sum(e.get("status") != "ok" for e in events),
        "avg_latency_ms": round(sum(e.get("latency_ms", 0) for e in events) / n, 2) if n else 0.0,
        "input_tokens": sum(e.get("input_tokens", 0) for e in events),
        "output_tokens": sum(e.get("output_tokens", 0) for e in events),
        "estimated_cost_usd": round(sum(e.get("estimated_cost_usd", 0) for e in events), 6),
    }
