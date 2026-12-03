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
