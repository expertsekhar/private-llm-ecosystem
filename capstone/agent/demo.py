from .runtime import AgentRuntime, Tool, ToolRegistry

def lookup_policy(topic: str) -> str:
    return f"Demo policy lookup for: {topic}"

def submit_request(request: str) -> str:
    return f"Demo request staged: {request}"

def build_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(Tool(
        name="lookup_policy", description="Read a sample policy topic",
        required=("topic",), properties={"topic": str}, handler=lookup_policy,
    ))
    registry.register(Tool(
        name="submit_request", description="Stage a request; requires human approval",
        required=("request",), properties={"request": str},
        handler=submit_request, side_effect=True,
    ))
    return registry

if __name__ == "__main__":
    agent = AgentRuntime(build_registry(), approval=lambda _name, _args: False)
    plan = [
        {"tool": "lookup_policy", "arguments": {"topic": "data retention"}},
        {"tool": "submit_request", "arguments": {"request": "create a data access ticket"}},
    ]
    print(agent.run(plan, session_id="sample-session"))
