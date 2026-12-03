"""SQLite-backed teaching control plane for enterprise AI governance.

This is a local reference implementation, not a hardened multi-tenant service.
Tenant identity and roles must be injected by trusted authentication middleware.
"""
from __future__ import annotations
import json
import sqlite3
import time
import uuid
import threading
from pathlib import Path
from typing import Any

def _synchronized(method):
    def wrapper(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)
    wrapper.__name__ = method.__name__
    wrapper.__doc__ = method.__doc__
    return wrapper

class ControlPlane:
    def __init__(self, path: str = "data/control_plane/control_plane.sqlite3") -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.RLock()
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS models (
          tenant_id TEXT NOT NULL, model_id TEXT NOT NULL, provider TEXT NOT NULL,
          endpoint_ref TEXT, status TEXT NOT NULL, metadata TEXT NOT NULL,
          created_at REAL NOT NULL, PRIMARY KEY(tenant_id, model_id));
        CREATE TABLE IF NOT EXISTS prompts (
          tenant_id TEXT NOT NULL, prompt_id TEXT NOT NULL, version INTEGER NOT NULL,
          body TEXT NOT NULL, created_by TEXT NOT NULL, created_at REAL NOT NULL,
          PRIMARY KEY(tenant_id, prompt_id, version));
        CREATE TABLE IF NOT EXISTS agents (
          tenant_id TEXT NOT NULL, agent_id TEXT NOT NULL, version TEXT NOT NULL,
          model_id TEXT NOT NULL, status TEXT NOT NULL, config TEXT NOT NULL,
          created_at REAL NOT NULL, PRIMARY KEY(tenant_id, agent_id));
        CREATE TABLE IF NOT EXISTS policies (
          tenant_id TEXT NOT NULL, policy_id TEXT NOT NULL, enabled INTEGER NOT NULL,
          rules TEXT NOT NULL, updated_at REAL NOT NULL,
          PRIMARY KEY(tenant_id, policy_id));
        CREATE TABLE IF NOT EXISTS approvals (
          approval_id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL, requester TEXT NOT NULL,
          action TEXT NOT NULL, payload_summary TEXT NOT NULL, status TEXT NOT NULL,
          reviewer TEXT, reason TEXT, created_at REAL NOT NULL, decided_at REAL);
        CREATE TABLE IF NOT EXISTS audit_events (
          event_id TEXT PRIMARY KEY, tenant_id TEXT NOT NULL, actor TEXT NOT NULL,
          action TEXT NOT NULL, resource_type TEXT NOT NULL, resource_id TEXT NOT NULL,
          outcome TEXT NOT NULL, details TEXT NOT NULL, created_at REAL NOT NULL);
        CREATE INDEX IF NOT EXISTS audit_tenant_time ON audit_events(tenant_id, created_at);
        """)
        self.db.commit()

    def close(self) -> None:
        self.db.close()

    @_synchronized
    def _audit(self, tenant: str, actor: str, action: str, kind: str,
               resource: str, outcome: str, details: dict | None = None) -> None:
        self.db.execute(
            "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), tenant, actor, action, kind, resource, outcome,
             json.dumps(details or {}, sort_keys=True), time.time()))
        self.db.commit()

    @_synchronized
    def register_model(self, tenant: str, actor: str, model_id: str, provider: str,
                       endpoint_ref: str = "", status: str = "active",
                       metadata: dict | None = None) -> None:
        if not all((tenant, actor, model_id, provider)):
            raise ValueError("tenant, actor, model_id and provider are required")
        if status not in {"active", "disabled", "deprecated"}:
            raise ValueError("Invalid model status")
        self.db.execute(
            "INSERT INTO models VALUES (?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(tenant_id, model_id) DO UPDATE SET provider=excluded.provider, "
            "endpoint_ref=excluded.endpoint_ref, status=excluded.status, metadata=excluded.metadata",
            (tenant, model_id, provider, endpoint_ref, status,
             json.dumps(metadata or {}, sort_keys=True), time.time()))
        self.db.commit()
        self._audit(tenant, actor, "model.register", "model", model_id, "success")

    @_synchronized
    def list_models(self, tenant: str) -> list[dict]:
        return [dict(r) | {"metadata": json.loads(r["metadata"])}
                for r in self.db.execute("SELECT * FROM models WHERE tenant_id=? ORDER BY model_id", (tenant,))]

    @_synchronized
    def publish_prompt(self, tenant: str, actor: str, prompt_id: str, body: str) -> int:
        if not body.strip():
            raise ValueError("Prompt body cannot be empty")
        row = self.db.execute(
            "SELECT COALESCE(MAX(version), 0) AS v FROM prompts WHERE tenant_id=? AND prompt_id=?",
            (tenant, prompt_id)).fetchone()
        version = int(row["v"]) + 1
        self.db.execute("INSERT INTO prompts VALUES (?, ?, ?, ?, ?, ?)",
                        (tenant, prompt_id, version, body, actor, time.time()))
        self.db.commit()
        self._audit(tenant, actor, "prompt.publish", "prompt", prompt_id, "success",
                    {"version": version})
        return version

    @_synchronized
    def get_prompt(self, tenant: str, prompt_id: str, version: int | None = None) -> dict | None:
        if version is None:
            row = self.db.execute(
                "SELECT * FROM prompts WHERE tenant_id=? AND prompt_id=? ORDER BY version DESC LIMIT 1",
                (tenant, prompt_id)).fetchone()
        else:
            row = self.db.execute(
                "SELECT * FROM prompts WHERE tenant_id=? AND prompt_id=? AND version=?",
                (tenant, prompt_id, version)).fetchone()
        return dict(row) if row else None

    @_synchronized
    def register_agent(self, tenant: str, actor: str, agent_id: str, version: str,
                       model_id: str, config: dict | None = None,
                       status: str = "draft") -> None:
        model = self.db.execute("SELECT status FROM models WHERE tenant_id=? AND model_id=?",
                                (tenant, model_id)).fetchone()
        if not model or model["status"] != "active":
            raise ValueError("Agent model must be registered and active in this tenant")
        if status not in {"draft", "active", "disabled"}:
            raise ValueError("Invalid agent status")
        self.db.execute(
            "INSERT INTO agents VALUES (?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(tenant_id, agent_id) DO UPDATE SET version=excluded.version, "
            "model_id=excluded.model_id, status=excluded.status, config=excluded.config",
            (tenant, agent_id, version, model_id, status,
             json.dumps(config or {}, sort_keys=True), time.time()))
        self.db.commit()
        self._audit(tenant, actor, "agent.register", "agent", agent_id, "success")

    @_synchronized
    def list_agents(self, tenant: str) -> list[dict]:
        return [dict(r) | {"config": json.loads(r["config"])}
                for r in self.db.execute("SELECT * FROM agents WHERE tenant_id=? ORDER BY agent_id", (tenant,))]

    @_synchronized
    def set_policy(self, tenant: str, actor: str, policy_id: str,
                   rules: dict, enabled: bool = True) -> None:
        self.db.execute(
            "INSERT INTO policies VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(tenant_id, policy_id) DO UPDATE SET enabled=excluded.enabled, "
            "rules=excluded.rules, updated_at=excluded.updated_at",
            (tenant, policy_id, int(enabled), json.dumps(rules, sort_keys=True), time.time()))
        self.db.commit()
        self._audit(tenant, actor, "policy.update", "policy", policy_id, "success")

    @_synchronized
    def evaluate_policy(self, tenant: str, policy_id: str, action: str,
                        risk: str = "low") -> dict:
        row = self.db.execute("SELECT * FROM policies WHERE tenant_id=? AND policy_id=?",
                              (tenant, policy_id)).fetchone()
        if not row or not row["enabled"]:
            return {"allowed": False, "reason": "policy_missing_or_disabled"}
        rules = json.loads(row["rules"])
        blocked = set(rules.get("blocked_actions", []))
        approval_risks = set(rules.get("approval_risks", ["high", "critical"]))
        if action in blocked:
            return {"allowed": False, "reason": "action_blocked"}
        if risk in approval_risks:
            return {"allowed": False, "requires_approval": True, "reason": "approval_required"}
        return {"allowed": True, "reason": "policy_allowed"}

    @_synchronized
    def request_approval(self, tenant: str, requester: str, action: str,
                         payload_summary: str) -> str:
        approval_id = str(uuid.uuid4())
        self.db.execute("INSERT INTO approvals VALUES (?, ?, ?, ?, ?, 'pending', NULL, NULL, ?, NULL)",
                        (approval_id, tenant, requester, action, payload_summary[:500], time.time()))
        self.db.commit()
        self._audit(tenant, requester, "approval.request", "approval", approval_id, "pending")
        return approval_id

    @_synchronized
    def decide_approval(self, tenant: str, reviewer: str, approval_id: str,
                        decision: str, reason: str) -> None:
        if decision not in {"approved", "rejected"}:
            raise ValueError("Decision must be approved or rejected")
        cur = self.db.execute(
            "UPDATE approvals SET status=?, reviewer=?, reason=?, decided_at=? "
            "WHERE tenant_id=? AND approval_id=? AND status='pending'",
            (decision, reviewer, reason[:500], time.time(), tenant, approval_id))
        if cur.rowcount != 1:
            raise ValueError("Pending approval not found for this tenant")
        self.db.commit()
        self._audit(tenant, reviewer, "approval.decide", "approval", approval_id, decision)

    @_synchronized
    def list_approvals(self, tenant: str) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM approvals WHERE tenant_id=? ORDER BY created_at DESC", (tenant,))]

    @_synchronized
    def audit_events(self, tenant: str, limit: int = 100) -> list[dict]:
        limit = max(1, min(limit, 500))
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM audit_events WHERE tenant_id=? ORDER BY created_at DESC LIMIT ?",
            (tenant, limit))]
