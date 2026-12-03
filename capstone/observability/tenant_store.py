"""Durable tenant-scoped operational telemetry store.

Only bounded numeric and categorical metadata is persisted. Prompt/completion
content and arbitrary attributes are intentionally not accepted.
"""
from __future__ import annotations

import sqlite3
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


class TelemetryStore:
    def __init__(self, database_path: str) -> None:
        Path(database_path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(database_path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        with self._lock:
            self._db.execute("""
                CREATE TABLE IF NOT EXISTS telemetry_events (
                    id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    occurred_at TEXT NOT NULL,
                    request_id TEXT NOT NULL,
                    model TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    status TEXT NOT NULL,
                    latency_ms REAL NOT NULL,
                    input_tokens INTEGER NOT NULL,
                    output_tokens INTEGER NOT NULL,
                    cost_usd REAL NOT NULL
                )
            """)
            self._db.execute("CREATE INDEX IF NOT EXISTS idx_telemetry_tenant_time ON telemetry_events(tenant_id, occurred_at)")
            self._db.commit()

    def record(self, tenant_id: str, event: dict[str, Any]) -> dict[str, Any]:
        occurred = event.get("occurred_at") or datetime.now(timezone.utc).isoformat()
        try:
            parsed = datetime.fromisoformat(occurred.replace("Z", "+00:00"))
        except (TypeError, ValueError) as exc:
            raise ValueError("occurred_at must be an ISO-8601 timestamp") from exc
        if parsed.tzinfo is None:
            raise ValueError("occurred_at must include a timezone")
        row = {
            "id": str(uuid.uuid4()), "tenant_id": tenant_id,
            "occurred_at": parsed.astimezone(timezone.utc).isoformat(),
            "request_id": event.get("request_id") or str(uuid.uuid4()),
            "model": event["model"], "operation": event["operation"],
            "status": event["status"], "latency_ms": event["latency_ms"],
            "input_tokens": event["input_tokens"], "output_tokens": event["output_tokens"],
            "cost_usd": event["cost_usd"],
        }
        with self._lock:
            self._db.execute("""INSERT INTO telemetry_events
                (id,tenant_id,occurred_at,request_id,model,operation,status,latency_ms,input_tokens,output_tokens,cost_usd)
                VALUES (:id,:tenant_id,:occurred_at,:request_id,:model,:operation,:status,:latency_ms,:input_tokens,:output_tokens,:cost_usd)""", row)
            self._db.commit()
        return {"id": row["id"], "occurred_at": row["occurred_at"], "status": "recorded"}

    def summary(self, tenant_id: str, window_minutes: int = 60) -> dict[str, Any]:
        since = (datetime.now(timezone.utc) - timedelta(minutes=window_minutes)).isoformat()
        with self._lock:
            rows = self._db.execute(
                "SELECT model,status,latency_ms,input_tokens,output_tokens,cost_usd FROM telemetry_events WHERE tenant_id=? AND occurred_at>=? ORDER BY latency_ms",
                (tenant_id, since),
            ).fetchall()
        n = len(rows)
        errors = sum(r["status"] != "ok" for r in rows)
        latencies = [r["latency_ms"] for r in rows]
        p95 = latencies[min(n - 1, max(0, int((n * .95) + .999999) - 1))] if n else 0.0
        by_model: dict[str, dict[str, Any]] = {}
        for r in rows:
            item = by_model.setdefault(r["model"], {"requests": 0, "errors": 0})
            item["requests"] += 1
            item["errors"] += int(r["status"] != "ok")
        return {
            "window_minutes": window_minutes, "requests": n, "errors": errors,
            "success_rate": round((n - errors) / n, 4) if n else 0.0,
            "avg_latency_ms": round(sum(latencies) / n, 2) if n else 0.0,
            "p95_latency_ms": round(p95, 2),
            "input_tokens": sum(r["input_tokens"] for r in rows),
            "output_tokens": sum(r["output_tokens"] for r in rows),
            "cost_usd": round(sum(r["cost_usd"] for r in rows), 6),
            "by_model": by_model,
        }
