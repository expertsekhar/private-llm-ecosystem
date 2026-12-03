# Enterprise AI Control Plane

A small FastAPI + SQLite reference implementation that brings model registry, prompt versioning, agent registry, policy decisions, human approvals and audit events under one control-plane API.

## Run locally
\`\`\`bash
pip install -r requirements.txt
uvicorn capstone.control_plane.api:create_app --factory --reload
\`\`\`
Open \`http://localhost:8000/docs\`.

The API expects these headers on protected routes:
- \`X-Tenant-ID\`
- \`X-Actor-ID\`
- \`X-Actor-Role\` (admin, operator, reviewer or viewer)

**Critical security warning:** these headers are caller-controlled demo identity only. This API is not safe for exposure to an untrusted network. In production, remove header-based identity and populate tenant, subject and roles from a verified OIDC/JWT identity middleware. Enforce tenant authorization centrally, use managed secrets, TLS, rate limits and database-level tenant isolation.

## API surface

| Area | Endpoints | Purpose |
|---|---|---|
| Models | GET/POST \`/models\` | Register and list tenant models |
| Prompts | GET \`/prompts/{id}\`, POST \`/prompts\` | Publish immutable numbered prompt versions |
| Agents | GET/POST \`/agents\` | Register agents against active tenant models |
| Policies | PUT \`/policies\`, POST \`/policies/{id}/evaluate\` | Block actions or require approval by risk |
| Approvals | GET/POST \`/approvals\`, POST \`/approvals/{id}/decision\` | Request and review human approvals |
| Audit | GET \`/audit\` | List tenant-scoped audit events |

## Demo role model
- admin: model and policy administration
- operator: prompt and agent registration; request approvals
- reviewer: approve or reject pending actions
- viewer: read-only access

This simple role hierarchy is educational. Production systems should use permission scopes and separation-of-duties rules, and should prevent requesters from approving their own requests.

## Data and limitations
SQLite stores local metadata. Prompt bodies are stored as versioned text. Model endpoint references should be opaque secret-manager references, never raw credentials. The audit table is application-append-only by convention, not tamper-proof. Production deployments need an external append-only audit sink, retention policy, integrity protection, backups, access monitoring and independent audit controls.

The policy evaluator is intentionally small and deterministic. Integrate policy decisions into every model and agent execution path; merely exposing an evaluation endpoint does not enforce policy across other services.
