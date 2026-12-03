import pytest
from capstone.agent.runtime import AgentRuntime, Tool, ToolRegistry, SessionMemory, redact

def registry():
    r = ToolRegistry()
    r.register(Tool("read_item", "read", ("key",), {"key": str},
                    lambda key: f"value:{key}"))
    r.register(Tool("write_item", "write", ("value",), {"value": str},
                    lambda value: f"saved:{value}", side_effect=True))
    return r

def test_unknown_tool_rejected():
    with pytest.raises(ValueError, match="not allowed"):
        AgentRuntime(registry()).run([{"tool": "shell", "arguments": {}}])

def test_unknown_argument_rejected():
    with pytest.raises(ValueError, match="Unknown"):
        AgentRuntime(registry()).run([{"tool": "read_item", "arguments": {"key": "x", "extra": 1}}])

def test_missing_argument_rejected():
    with pytest.raises(ValueError, match="Missing"):
        AgentRuntime(registry()).run([{"tool": "read_item", "arguments": {}}])

def test_side_effect_requires_approval():
    result = AgentRuntime(registry()).run([
        {"tool": "write_item", "arguments": {"value": "demo"}}
    ])
    assert result["outputs"][0]["status"] == "approval_required"

def test_approved_side_effect_executes():
    result = AgentRuntime(registry(), approval=lambda _n, _a: True).run([
        {"tool": "write_item", "arguments": {"value": "demo"}}
    ])
    assert result["outputs"][0]["status"] == "ok"

def test_plan_limit():
    with pytest.raises(ValueError, match="maximum"):
        AgentRuntime(registry(), max_calls=1).run([
            {"tool": "read_item", "arguments": {"key": "a"}},
            {"tool": "read_item", "arguments": {"key": "b"}},
        ])

def test_memory_is_session_scoped(tmp_path):
    memory = SessionMemory(str(tmp_path / "memory.sqlite3"))
    memory.add("a", "hello")
    memory.add("b", "private")
    assert memory.get("a") == ["hello"]
    assert memory.get("b") == ["private"]
    memory.close()

def test_secret_redaction():
    assert "supersecret" not in redact("api_key=supersecret")
