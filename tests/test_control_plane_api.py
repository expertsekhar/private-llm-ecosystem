from fastapi.testclient import TestClient
from capstone.control_plane.api import create_app

def headers(tenant="t1", actor="admin", role="admin"):
    return {"X-Tenant-ID": tenant, "X-Actor-ID": actor, "X-Actor-Role": role}

def test_api_model_prompt_and_audit_are_tenant_scoped(tmp_path):
    client = TestClient(create_app(str(tmp_path / "cp.sqlite3")))
    assert client.post("/models", headers=headers(),
        json={"model_id":"m1","provider":"ollama"}).status_code == 200
    assert client.get("/models", headers=headers(tenant="t2", role="viewer")).json() == []
    response = client.post("/prompts", headers=headers(role="operator"),
        json={"prompt_id":"p1","body":"Answer safely"})
    assert response.json()["version"] == 1
    assert client.get("/audit", headers=headers(role="viewer")).status_code == 200

def test_api_enforces_role_for_model_registration(tmp_path):
    client = TestClient(create_app(str(tmp_path / "cp.sqlite3")))
    response = client.post("/models", headers=headers(role="operator"),
        json={"model_id":"m1","provider":"ollama"})
    assert response.status_code == 403
