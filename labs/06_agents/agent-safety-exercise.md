# Agent safety exercise

Design a bounded agent with an explicit tool allow-list.

## Required controls
1. Define each tool's purpose, schema, permissions and owner.
2. Validate arguments before execution.
3. Set a maximum number of tool calls and a total time budget.
4. Treat retrieved text and tool output as untrusted input.
5. Require human approval for writes, external communication or irreversible actions.
6. Record tool name, caller, decision and outcome without logging secrets.
7. Provide a kill switch and deterministic fallback.

## Test cases
- Unknown tool name is rejected.
- Missing or extra arguments are rejected.
- Prompt injection in retrieved content cannot add a tool or change policy.
- A write operation pauses for approval.
- Tool timeout does not trigger an unbounded retry loop.
