# Enterprise agent reference architecture

```mermaid
flowchart TD
  U[User or business application] --> I[Identity and policy gateway]
  I --> O[Orchestrator]
  O --> P[Plan proposal from approved model]
  P --> V[Plan and argument validator]
  V --> G[Tool allow-list and policy checks]
  G --> H{Side effect?}
  H -->|Yes| A[Human approval]
  H -->|No| X[Read-only tool executor]
  A -->|Approved| X
  A -->|Rejected| R[Safe response]
  X --> T[Execution trace and audit]
  X --> M[Session memory]
  T --> O
  M --> O
  O --> U
```

## Trust boundaries
- Model output is untrusted and cannot directly execute code.
- Retrieved documents and tool results are untrusted data, not system policy.
- Every tool has a narrow schema and least-privilege identity.
- Side effects require approval appropriate to their impact.
- Memory is session-scoped, retention-limited and subject to privacy controls.
- Traces must avoid secrets and unnecessary sensitive content.

The diagram is a conceptual reference. A production deployment additionally needs identity integration, durable approval records, distributed execution controls, isolation, secrets management, threat modelling and operational runbooks.
