# Enterprise AI Operations Console

The control-plane API exposes a tenant-scoped operational overview and canary-evaluation endpoint.

## Endpoints

| Endpoint | Method | Permission | Purpose |
|---|---|---|---|
| `/ops/overview` | GET | `audit:read` | Model/agent inventory, pending approvals, model release inventory and recent audit events |
| `/ops/models/{model_id}/releases` | GET | `audit:read` | Version history for a model registered in the caller's tenant |
| `/ops/canary/evaluate` | POST | `models:write` | Evaluate supplied baseline/canary metrics against policy thresholds |

The endpoints use the same OIDC-authenticated principal as the rest of the control plane. Tenant scope is taken from verified identity context; callers cannot choose a tenant in request parameters.

## Run

```bash
uvicorn capstone.control_plane.api:create_app --factory --host 127.0.0.1 --port 8080
```

Configure OIDC using `.env.control-plane.example`.

## Example overview request

```bash
curl -H "Authorization: Bearer $ACCESS_TOKEN" http://127.0.0.1:8080/ops/overview
```

## Example canary evaluation

Send baseline and canary request counts, error counts, p95 latency, cost per 1,000 requests and quality pass rate to `/ops/canary/evaluate`. The response recommends `hold`, `manual_promotion_review` or `rollback` according to configured thresholds.

The evaluation endpoint returns a recommendation only. It does not perform rollback or promotion. The separately tested LLMOps controller can perform a guarded rollback when supplied trusted evidence and a lifecycle registry.

## Current scope and limitations

- This is an authenticated JSON dashboard API, not yet a browser-rendered graphical dashboard.
- The overview aggregates control-plane inventory, pending approvals, registered model releases and recent audit events.
- Telemetry is intentionally excluded because the current JSONL schema is not tenant-partitioned. Do not expose global telemetry to tenant users.
- Canary metrics are caller-supplied in this reference implementation. Production should derive them from trusted time-windowed telemetry and signed evaluation evidence.
- SQLite and application-level audit records are learning foundations, not high-availability or tamper-proof storage.
- Production hardening requires managed storage, immutable audit sink, role review, rate limiting, backup/restore and end-to-end tests.
