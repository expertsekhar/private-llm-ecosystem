# Enterprise AI Control Plane

A FastAPI + SQLite reference implementation for model registry, prompt versioning, agent registry, policy decisions, human approvals and audit events.

## Run locally
\`\`\`bash
pip install -r requirements.txt
cp .env.control-plane.example .env.control-plane
# Set issuer, audience and JWKS URL for your identity provider.
set -a; source .env.control-plane; set +a
uvicorn capstone.control_plane.api:create_app --factory --reload
\`\`\`
Open \`http://localhost:8000/docs\`. Obtain an access token for the configured API audience and use the Swagger Authorize control with a Bearer token.

## Authentication and authorization
Protected routes require a signed JWT bearer token. The API validates signature through the configured JWKS, issuer, audience, algorithm and required claims. Tenant, actor and role values are read from the validated token; caller-supplied identity headers are not used.

See [identity and access management](../../docs/identity-and-access-management.md) for Microsoft Entra ID configuration and claim mapping. Confirm your tenant's actual claim names before deployment.

Roles are mapped to explicit permissions in \`permissions.py\`:
- admin: all control-plane permissions
- operator: prompt and agent administration; request approvals
- reviewer: decide approvals; cannot publish prompts or register agents
- viewer: read-only access

The API prevents a requester from approving their own pending request. For higher assurance, bind approval to a canonical action payload digest and revalidate it at execution time.

## API surface
| Area | Endpoints | Purpose |
|---|---|---|
| Models | GET/POST \`/models\` | Register and list tenant models |
| Prompts | GET \`/prompts/{id}\`, POST \`/prompts\` | Publish immutable numbered prompt versions |
| Agents | GET/POST \`/agents\` | Register agents against active tenant models |
| Policies | PUT \`/policies\`, POST \`/policies/{id}/evaluate\` | Block actions or require approval by risk |
| Approvals | GET/POST \`/approvals\`, POST \`/approvals/{id}/decision\` | Request and review human approvals |
| Audit | GET \`/audit\` | List tenant-scoped audit events |

## Data and limitations
SQLite stores local metadata. Prompt bodies are stored as versioned text. Model endpoint references should be opaque secret-manager references, never raw credentials. The audit table is application-append-only by convention, not tamper-proof. Production deployments need an external append-only audit sink, retention policy, integrity protection, backups, access monitoring and independent audit controls.

The policy evaluator is deterministic, but each inference, RAG and agent runtime must call policy enforcement before execution. This API sample does not automatically intercept other services. It is a learning baseline, not production certification. Use TLS, managed secrets, rate limiting, database-level tenant isolation and hardened deployment configuration.
