# Enterprise AI runtime security

## Reference execution path
1. Authenticate the caller and derive tenant, subject, roles and groups from verified identity claims.
2. Enforce request size, content type, rate and concurrency limits at the gateway.
3. Apply input validation and record heuristic prompt-risk signals.
4. Retrieve only documents permitted by server-derived identity and document ACLs.
5. Before every tool call, check tenant context, a server-side tool allow-list, policy decision and any required human approval.
6. Resolve credentials from a managed secret store at the point of use; pass opaque references through configuration.
7. Execute tools in isolated workers with least privilege, bounded CPU/memory/time, restricted filesystem and network egress.
8. Emit privacy-conscious audit events with correlation ID, tenant, actor, policy decision, tool name, duration and outcome. Do not log raw prompts, tokens, credentials or retrieved sensitive text by default.

## Included code
- \`capstone/security/runtime.py\`: bounded prompt input, heuristic risk signals, thread-safe in-process sliding-window limiter, environment-backed secret-reference example, and fail-closed tool authorization.
- \`tests/test_runtime_security.py\`: unit tests for those controls.

The prompt scanner is a triage heuristic, not a prompt-injection detector or security boundary. A match should trigger review or stronger policy, while no match must never be treated as proof of safety. Prompt injection can be indirect, multilingual, obfuscated or embedded in retrieved content.

The in-process rate limiter is suitable only for a single process demonstration. Use a shared gateway or Redis-backed limiter in multi-worker or distributed deployments. Environment variables are a development secret resolver; use a cloud secret manager or vault with workload identity in production.

## Tool isolation requirements
Do not execute model-generated shell commands in the API process. Run tools as separate, narrowly privileged workers or containers. Apply read-only root filesystems, non-root UID, dropped Linux capabilities, seccomp/AppArmor, CPU/memory/PID quotas, execution deadlines, explicit egress allow-lists, short-lived credentials and disposable workspaces. Treat tool output and retrieved documents as untrusted input.

## Policy enforcement
Call \`enforce_tool_execution\` immediately before dispatching a tool. Supply a policy callback that obtains a decision from the authoritative policy service using a tenant ID from verified identity. If the policy service is unavailable, execution is denied. The approval callback must validate a pending approval against the exact action and canonical payload digest; the included generic callback signature is only a teaching seam.

## Production checklist
- [ ] Gateway-level TLS, WAF, request-size limits, rate and concurrency controls
- [ ] OIDC/JWT validation and server-derived tenant identity
- [ ] Per-tenant model and tool allow-lists
- [ ] RAG ACL filtering before context reaches the model
- [ ] Tool execution isolated from API and model-serving processes
- [ ] Secrets stored in managed vault; rotation and access logging enabled
- [ ] Policy and approval checks on every side-effecting action
- [ ] Audit events exported to immutable/append-only storage
- [ ] Prompt injection, data exfiltration and cross-tenant adversarial tests
- [ ] Load, failover, backup/restore and incident-response exercises
