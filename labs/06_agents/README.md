# Lab 06 — Bounded agent runtime

Run the demonstration with:

```bash
python -m capstone.agent.demo
pytest -q tests/test_agent_runtime.py
```

Inspect `capstone/agent/runtime.py`. Try to:
1. Register a read-only tool and a side-effecting tool.
2. Submit an unknown tool and confirm it is rejected.
3. Omit a required argument and observe validation.
4. Run a side-effecting tool without approval, then with explicit approval.
5. Lower the call budget and test plan rejection.
6. Store memory under two session IDs and verify isolation.

The demo uses deterministic plans rather than an LLM planner. This is intentional: model output should be treated as an untrusted proposal and must pass the same allow-list, schema, approval and budget checks.
