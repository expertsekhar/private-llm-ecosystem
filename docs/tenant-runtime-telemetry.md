# Tenant-scoped runtime telemetry

The control plane exposes a minimal structured telemetry ingestion path for the Operations Dashboard.

## API

- `POST /ops/telemetry/events` — requires `telemetry:write`.
- `GET /ops/telemetry/summary?window_minutes=60` — requires `telemetry:read`; accepts 1–10,080 minutes.

The tenant is taken exclusively from the verified OIDC `Principal`. The request schema rejects unknown fields, including a caller-supplied `tenant_id`, prompt, completion, or arbitrary attributes. Events contain only model/operation/status labels, latency, token counts, estimated USD cost, request ID and optional ISO-8601 timestamp.

Example event:

```json
{
  "model": "private-model-v1",
  "operation": "chat",
  "status": "ok",
  "latency_ms": 184.2,
  "input_tokens": 720,
  "output_tokens": 210,
  "cost_usd": 0.0018
}
```

Example producer call:

```bash
curl -X POST "$CONTROL_PLANE_URL/ops/telemetry/events" \
  -H "Authorization: Bearer $OIDC_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"model":"private-model-v1","operation":"chat","status":"ok","latency_ms":184.2,"input_tokens":720,"output_tokens":210,"cost_usd":0.0018}'
```

The default database is `data/control_plane/telemetry.sqlite3`; override it with `TELEMETRY_DATABASE`. The dashboard fetches a 60-minute summary after loading the authenticated tenant overview. Its demo figures are illustrative only.

## Security and operational limits

- Do not send prompts, completions, document text, secrets, user identifiers, or arbitrary metadata.
- Producers must authenticate with a verified identity whose tenant claim is controlled by the identity provider. Never mint telemetry tokens from client input.
- The SQLite store is a reference implementation; use a managed database/queue, retention policy, encryption, backup, and tenant-aware operational controls at scale.
- The serving gateway does not automatically emit to this endpoint yet. A trusted server-side producer must submit events; therefore an empty summary means no events were ingested, not that the service has had zero traffic.
- Cost is producer-supplied estimate, not invoice-grade billing. Percentile calculations are over the retained query window; high-cardinality model labels should be controlled by producers.
