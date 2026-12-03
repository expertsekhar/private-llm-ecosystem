import pytest
from capstone.control_plane.store import ControlPlane

@pytest.fixture
def cp(tmp_path):
    instance = ControlPlane(str(tmp_path / "control.sqlite3"))
    yield instance
    instance.close()

def test_model_registry_is_tenant_scoped(cp):
    cp.register_model("tenant-a", "admin", "model-1", "ollama")
    assert len(cp.list_models("tenant-a")) == 1
    assert cp.list_models("tenant-b") == []

def test_prompt_versions_are_immutable_and_increment(cp):
    assert cp.publish_prompt("t1", "editor", "support", "v1") == 1
    assert cp.publish_prompt("t1", "editor", "support", "v2") == 2
    assert cp.get_prompt("t1", "support")["body"] == "v2"
    assert cp.get_prompt("t1", "support", 1)["body"] == "v1"

def test_agent_requires_active_model_in_same_tenant(cp):
    with pytest.raises(ValueError):
        cp.register_agent("t1", "ops", "agent", "1", "missing")
    cp.register_model("t1", "admin", "m1", "ollama")
    cp.register_agent("t1", "ops", "agent", "1", "m1")
    assert cp.list_agents("t1")[0]["agent_id"] == "agent"

def test_policy_blocks_and_requires_approval(cp):
    cp.set_policy("t1", "admin", "default",
                  {"blocked_actions": ["delete_all"], "approval_risks": ["high"]})
    assert cp.evaluate_policy("t1", "default", "delete_all")["allowed"] is False
    assert cp.evaluate_policy("t1", "default", "export", "high")["requires_approval"]
    assert cp.evaluate_policy("t1", "default", "search", "low")["allowed"]

def test_approval_lifecycle_and_tenant_isolation(cp):
    aid = cp.request_approval("t1", "user1", "publish", "Release version 2")
    with pytest.raises(ValueError):
        cp.decide_approval("t2", "reviewer", aid, "approved", "wrong tenant")
    cp.decide_approval("t1", "reviewer", aid, "approved", "Reviewed")
    assert cp.list_approvals("t1")[0]["status"] == "approved"
    with pytest.raises(ValueError):
        cp.decide_approval("t1", "reviewer", aid, "rejected", "duplicate")

def test_audit_records_actions(cp):
    cp.register_model("t1", "admin", "m1", "ollama")
    events = cp.audit_events("t1")
    assert events[0]["action"] == "model.register"
    assert cp.audit_events("t2") == []
