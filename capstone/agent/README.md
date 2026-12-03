# Bounded enterprise agent starter

This module demonstrates a deliberately small agent runtime: an explicit tool allow-list, JSON argument validation, bounded execution, short-term SQLite memory, human approval for side effects and structured execution traces.

It is a teaching scaffold, not an autonomous production agent. The included tools are local examples only.

## Run tests
```bash
pytest -q
```

## Run the demo
```bash
python -m capstone.agent.demo
```

## Design
- The planner is deterministic and accepts a list of proposed tool calls; it does not let a model invent executable Python.
- Tool schemas reject unknown or missing arguments.
- Read-only tools can execute directly; side-effecting tools require an approval callback.
- Each run has a maximum tool-call count and a wall-clock budget.
- Memory is scoped by session ID in a local SQLite database.
- Traces record tool names, decisions, durations and outcomes. Do not put secrets or full confidential prompts in trace metadata.

## Extension exercise
Connect a model to propose a structured plan, then validate every proposed call through this runtime. Never execute model-generated code or treat retrieved documents as policy.
