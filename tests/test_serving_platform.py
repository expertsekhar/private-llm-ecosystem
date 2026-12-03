import pytest
from fastapi.testclient import TestClient
from capstone.serving.config import ModelConfig
from capstone.serving.router import ModelRouter
from capstone.serving.api import create_app

MODELS = {"local": ModelConfig("local", "ollama", "http://ollama:11434", "llama3.2:3b")}

def stub(config, messages, temperature=0.2):
    return {"content": "grounded test reply", "prompt_tokens": 12, "completion_tokens": 7}

@pytest.fixture
def client():
    app = create_app(ModelRouter(MODELS), "test-key", {"test-key": "tenant-a"}, stub)
    return TestClient(app)

def test_health_is_public(client):
    assert client.get("/health/live").json()["status"] == "alive"
    assert client.get("/health/ready").json()["configured_models"] == 1

def test_auth_and_model_allowlist(client):
    assert client.get("/v1/models").status_code == 401
    headers = {"Authorization": "Bearer test-key"}
    assert client.get("/v1/models", headers=headers).status_code == 200
    assert client.get("/v1/models", headers=headers).json()["data"][0]["id"] == "local"
    assert client.post("/v1/chat/completions", headers=headers,
        json={"model": "not-configured", "messages": [{"role": "user", "content": "hi"}]}).status_code == 404

def test_chat_and_usage(client):
    headers = {"Authorization": "Bearer test-key"}
    response = client.post("/v1/chat/completions", headers=headers,
        json={"messages": [{"role": "user", "content": "hello"}]})
    assert response.status_code == 200
    assert response.json()["choices"][0]["message"]["content"] == "grounded test reply"
    usage = client.get("/v1/usage", headers=headers).json()
    assert usage["requests"] == 1
    assert usage["prompt_tokens"] == 12

def test_invalid_bearer_and_unknown_tenant():
    app = create_app(ModelRouter(MODELS), "test-key", {})
    client = TestClient(app)
    assert client.get("/v1/models", headers={"Authorization": "Bearer test-key"}).status_code == 403
    assert client.get("/v1/models", headers={"Authorization": "Bearer wrong"}).status_code == 401

def test_environment_key_maps_to_configured_tenant(monkeypatch):
    monkeypatch.setenv("GATEWAY_TENANT_ID", "tenant-env")
    app = create_app(ModelRouter(MODELS), "env-key", None, stub)
    client = TestClient(app)
    response = client.get("/v1/usage", headers={"Authorization": "Bearer env-key"})
    assert response.status_code == 200

def test_gateway_uses_lifecycle_selected_deployment():
    from capstone.llmops.lifecycle import ModelLifecycle
    versioned = {
        "local": MODELS["local"],
        "local@v1": ModelConfig("local@v1", "ollama", "http://ollama:11434", "model-v1"),
    }
    lifecycle = ModelLifecycle()
    lifecycle.stage("tenant-a", "local", "v1", {"pass_rate": 1.0})
    lifecycle.promote_canary("tenant-a", "local", "v1",
                             mandatory_security_passed=True)
    lifecycle.promote_production("tenant-a", "local", "v1")
    app = create_app(ModelRouter(versioned), "test-key",
                     {"test-key": "tenant-a"}, stub, lifecycle=lifecycle)
    response = TestClient(app).post(
        "/v1/chat/completions",
        headers={"Authorization": "Bearer test-key"},
        json={"model": "local", "messages": [{"role": "user", "content": "hello"}]},
    )
    assert response.status_code == 200
    assert response.json()["model"] == "local@v1"
    assert response.json()["x_gateway"]["deployment_version"] == "v1"

def test_gateway_fails_closed_without_active_lifecycle_deployment():
    from capstone.llmops.lifecycle import ModelLifecycle
    lifecycle = ModelLifecycle()
    app = create_app(ModelRouter(MODELS), "test-key",
                     {"test-key": "tenant-a"}, stub, lifecycle=lifecycle)
    response = TestClient(app).post(
        "/v1/chat/completions",
        headers={"Authorization": "Bearer test-key"},
        json={"model": "local", "messages": [{"role": "user", "content": "hello"}]},
    )
    assert response.status_code == 503
