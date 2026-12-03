from fastapi.testclient import TestClient
from capstone.control_plane.api import create_app
from capstone.control_plane.auth import Principal

def make_client(tmp_path, role="admin", actor="admin", tenant="t1"):
    principal = Principal(tenant, actor, frozenset({role}))
    return TestClient(create_app(str(tmp_path / "cp.sqlite3"),
                                 identity_dependency=lambda: principal))

def test_api_model_prompt_and_audit_are_tenant_scoped(tmp_path):
    client = make_client(tmp_path)
    assert client.post("/models", json={"model_id":"m1","provider":"ollama"}).status_code == 200
    other_tenant = make_client(tmp_path, role="viewer", tenant="t2")
    assert other_tenant.get("/models").json() == []
    operator = make_client(tmp_path, role="operator", actor="operator1")
    response = operator.post("/prompts", json={"prompt_id":"p1","body":"Answer safely"})
    assert response.json()["version"] == 1
    viewer = make_client(tmp_path, role="viewer", actor="reader")
    assert viewer.get("/audit").status_code == 200

def test_api_enforces_role_for_model_registration(tmp_path):
    client = make_client(tmp_path, role="operator")
    assert client.post("/models", json={"model_id":"m1","provider":"ollama"}).status_code == 403

def test_reviewer_cannot_publish_prompts(tmp_path):
    client = make_client(tmp_path, role="reviewer")
    assert client.post("/prompts", json={"prompt_id":"p1","body":"No"}).status_code == 403

def test_requester_cannot_approve_own_action(tmp_path):
    client = make_client(tmp_path, role="admin", actor="same-user")
    request = client.post("/approvals", json={"action":"publish","payload_summary":"release"})
    approval_id = request.json()["approval_id"]
    response = client.post(f"/approvals/{approval_id}/decision",
                           json={"decision":"approved","reason":"self review"})
    assert response.status_code == 403

def test_default_app_requires_bearer_token(tmp_path):
    client = TestClient(create_app(str(tmp_path / "cp.sqlite3")))
    assert client.get("/models").status_code == 401

def test_operations_overview_is_tenant_scoped(tmp_path):
    admin = make_client(tmp_path, role="admin", actor="admin", tenant="tenant-a")
    admin.post("/models", json={"model_id": "model-a", "provider": "ollama"})
    admin.post("/agents", json={"agent_id": "agent-a", "version": "1",
                                "model_id": "model-a", "status": "active"})
    admin.post("/approvals", json={"action": "deploy", "payload_summary": "release v2"})
    overview = admin.get("/ops/overview")
    assert overview.status_code == 200
    data = overview.json()
    assert data["inventory"]["models"] == 1
    assert data["inventory"]["agents"] == 1
    assert data["inventory"]["approvals_pending"] == 1
    assert data["pending_approvals"][0]["action"] == "deploy"

    tenant_b = make_client(tmp_path, role="viewer", actor="reader", tenant="tenant-b")
    other = tenant_b.get("/ops/overview").json()
    assert other["inventory"]["models"] == 0
    assert other["inventory"]["approvals_pending"] == 0

def test_operations_console_requires_read_permission(tmp_path):
    operator = make_client(tmp_path, role="operator")
    assert operator.get("/ops/overview").status_code == 200
    viewer = make_client(tmp_path, role="viewer")
    assert viewer.get("/ops/overview").status_code == 200

def test_canary_evaluation_endpoint_requires_write_permission(tmp_path):
    admin = make_client(tmp_path, role="admin")
    payload = {
        "baseline": {"requests": 200, "errors": 2, "p95_latency_ms": 100,
                     "cost_per_1k_requests": 1.0, "quality_pass_rate": 0.99},
        "canary": {"requests": 200, "errors": 30, "p95_latency_ms": 110,
                   "cost_per_1k_requests": 1.1, "quality_pass_rate": 0.98},
    }
    response = admin.post("/ops/canary/evaluate", json=payload)
    assert response.status_code == 200
    assert response.json()["recommended_action"] == "rollback"
    viewer = make_client(tmp_path, role="viewer")
    assert viewer.post("/ops/canary/evaluate", json=payload).status_code == 403

def test_dashboard_cors_requires_explicit_origin_allowlist(tmp_path, monkeypatch):
    monkeypatch.setenv("CONTROL_PLANE_CORS_ORIGINS", "https://dashboard.example.com")
    client = make_client(tmp_path, role="viewer")
    response = client.options(
        "/ops/overview",
        headers={"Origin": "https://dashboard.example.com",
                 "Access-Control-Request-Method": "GET",
                 "Access-Control-Request-Headers": "authorization"},
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://dashboard.example.com"

def test_dashboard_cors_does_not_allow_unlisted_origin(tmp_path, monkeypatch):
    monkeypatch.setenv("CONTROL_PLANE_CORS_ORIGINS", "https://dashboard.example.com")
    client = make_client(tmp_path, role="viewer")
    response = client.options(
        "/ops/overview",
        headers={"Origin": "https://attacker.example",
                 "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in response.headers

def test_dashboard_cors_rejects_wildcard(tmp_path, monkeypatch):
    monkeypatch.setenv("CONTROL_PLANE_CORS_ORIGINS", "*")
    import pytest
    with pytest.raises(ValueError, match="Wildcard CORS"):
        create_app(str(tmp_path / "wildcard.sqlite3"))


def test_tenant_telemetry_ingestion_and_summary_are_isolated(tmp_path):
    admin = make_client(tmp_path, role="admin", tenant="tenant-a")
    payload = {"model": "private-model-v1", "operation": "chat",
               "status": "ok", "latency_ms": 125.5,
               "input_tokens": 100, "output_tokens": 40, "cost_usd": 0.002}
    response = admin.post("/ops/telemetry/events", json=payload)
    assert response.status_code == 200
    summary = admin.get("/ops/telemetry/summary?window_minutes=60").json()
    assert summary["requests"] == 1
    assert summary["success_rate"] == 1.0
    assert summary["input_tokens"] == 100
    assert summary["output_tokens"] == 40
    assert summary["cost_usd"] == 0.002

    tenant_b = make_client(tmp_path, role="admin", tenant="tenant-b")
    assert tenant_b.get("/ops/telemetry/summary").json()["requests"] == 0


def test_telemetry_rejects_tenant_spoof_and_content_fields(tmp_path):
    client = make_client(tmp_path, role="admin")
    payload = {"tenant_id": "victim", "model": "m1", "operation": "chat",
               "status": "ok", "latency_ms": 1, "prompt": "private"}
    assert client.post("/ops/telemetry/events", json=payload).status_code == 422


def test_telemetry_requires_write_and_read_permissions(tmp_path):
    viewer = make_client(tmp_path, role="viewer")
    payload = {"model": "m1", "operation": "chat", "status": "ok", "latency_ms": 1}
    assert viewer.post("/ops/telemetry/events", json=payload).status_code == 403
    assert viewer.get("/ops/telemetry/summary").status_code == 200


def test_telemetry_validates_window_and_numeric_bounds(tmp_path):
    client = make_client(tmp_path, role="admin")
    assert client.get("/ops/telemetry/summary?window_minutes=20000").status_code == 400
    payload = {"model": "m1", "operation": "chat", "status": "ok", "latency_ms": -1}
    assert client.post("/ops/telemetry/events", json=payload).status_code == 422
