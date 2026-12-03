"""SQLite model lifecycle registry with evaluation-gated promotion and rollback."""
from __future__ import annotations
import json
import sqlite3
import time
from pathlib import Path
from threading import RLock

class ModelLifecycle:
    STATES = {"staged", "canary", "production", "disabled"}

    def __init__(self, path: str = ":memory:"):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.lock = RLock()
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS deployments (
          tenant TEXT NOT NULL, model TEXT NOT NULL, version TEXT NOT NULL,
          state TEXT NOT NULL, eval_score REAL NOT NULL, eval_report TEXT NOT NULL,
          canary_percent INTEGER NOT NULL DEFAULT 0, created REAL NOT NULL,
          PRIMARY KEY(tenant, model, version));
        CREATE TABLE IF NOT EXISTS active_versions (
          tenant TEXT NOT NULL, model TEXT NOT NULL, version TEXT NOT NULL,
          PRIMARY KEY(tenant, model));
        """)
        self.db.commit()

    def stage(self, tenant: str, model: str, version: str, eval_report: dict) -> None:
        if not all((tenant, model, version)):
            raise ValueError("tenant, model and version are required")
        score = float(eval_report.get("pass_rate", -1))
        if not 0 <= score <= 1:
            raise ValueError("Evaluation report must include pass_rate from 0 to 1")
        with self.lock:
            self.db.execute("INSERT INTO deployments VALUES (?, ?, ?, 'staged', ?, ?, 0, ?)",
                (tenant, model, version, score, json.dumps(eval_report, sort_keys=True), time.time()))
            self.db.commit()

    def promote_canary(self, tenant: str, model: str, version: str,
                       *, minimum_pass_rate: float = 1.0, canary_percent: int = 10,
                       mandatory_security_passed: bool = False) -> None:
        if not 1 <= canary_percent <= 99:
            raise ValueError("Canary percentage must be between 1 and 99")
        with self.lock:
            row = self._get(tenant, model, version)
            if not row or row["state"] != "staged":
                raise ValueError("Only a staged model version can enter canary")
            report = json.loads(row["eval_report"])
            if row["eval_score"] < minimum_pass_rate or not mandatory_security_passed:
                raise ValueError("Evaluation gate failed; canary promotion denied")
            self.db.execute("UPDATE deployments SET state='canary', canary_percent=? WHERE tenant=? AND model=? AND version=?",
                            (canary_percent, tenant, model, version))
            self.db.commit()

    def promote_production(self, tenant: str, model: str, version: str) -> None:
        with self.lock:
            row = self._get(tenant, model, version)
            if not row or row["state"] != "canary":
                raise ValueError("Only a canary version can be promoted")
            self.db.execute("UPDATE deployments SET state='disabled', canary_percent=0 WHERE tenant=? AND model=? AND state='production'",
                            (tenant, model))
            self.db.execute("UPDATE deployments SET state='production', canary_percent=0 WHERE tenant=? AND model=? AND version=?",
                            (tenant, model, version))
            self.db.execute("INSERT INTO active_versions VALUES (?, ?, ?) ON CONFLICT(tenant, model) DO UPDATE SET version=excluded.version",
                            (tenant, model, version))
            self.db.commit()

    def rollback(self, tenant: str, model: str, previous_version: str) -> None:
        with self.lock:
            row = self._get(tenant, model, previous_version)
            if not row or row["state"] not in {"disabled", "production"}:
                raise ValueError("Rollback target must be a known previously deployed version")
            self.db.execute("UPDATE deployments SET state='disabled', canary_percent=0 WHERE tenant=? AND model=? AND state IN ('production','canary')",
                            (tenant, model))
            self.db.execute("UPDATE deployments SET state='production', canary_percent=0 WHERE tenant=? AND model=? AND version=?",
                            (tenant, model, previous_version))
            self.db.execute("INSERT INTO active_versions VALUES (?, ?, ?) ON CONFLICT(tenant, model) DO UPDATE SET version=excluded.version",
                            (tenant, model, previous_version))
            self.db.commit()

    def resolve(self, tenant: str, model: str, cohort_key: str) -> str:
        """Stable cohort routing; callers must provide a trusted tenant-scoped key."""
        import hashlib
        with self.lock:
            active = self.db.execute("SELECT version FROM active_versions WHERE tenant=? AND model=?",
                                     (tenant, model)).fetchone()
            canary = self.db.execute("SELECT version, canary_percent FROM deployments WHERE tenant=? AND model=? AND state='canary' ORDER BY created DESC LIMIT 1",
                                     (tenant, model)).fetchone()
            if canary and int(hashlib.sha256(f"{tenant}:{cohort_key}".encode()).hexdigest()[:8], 16) % 100 < canary["canary_percent"]:
                return canary["version"]
            if active:
                return active["version"]
            raise LookupError("No production model version is active")

    def list_versions(self, tenant: str, model: str) -> list[dict]:
        with self.lock:
            return [dict(r) for r in self.db.execute(
                "SELECT tenant, model, version, state, eval_score, canary_percent, created FROM deployments WHERE tenant=? AND model=? ORDER BY created",
                (tenant, model))]

    def _get(self, tenant: str, model: str, version: str):
        return self.db.execute("SELECT * FROM deployments WHERE tenant=? AND model=? AND version=?",
                               (tenant, model, version)).fetchone()

    def close(self):
        self.db.close()
