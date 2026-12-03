# Enterprise Private LLM Deployment Platform

## Architecture
```mermaid
flowchart LR
  C[Enterprise Client] --> G[Authenticated API Gateway]
  G --> Q[Tenant Quota and Usage Meter]
  Q --> R[Server-side Model Router]
  R --> O[Ollama Local Inference]
  R --> V[Private OpenAI-compatible Endpoint]
  O --> M[(Persistent Model Volume)]
  Q --> B[Usage and Cost Telemetry]
```

## Included
- OpenAI-compatible chat completions endpoint.
- Ollama and OpenAI-compatible inference adapters.
- Server-side model allow-list and explicit model selection.
- Bearer credential validation and tenant mapping.
- Per-tenant in-process request quota and token/cost aggregation.
- Liveness and readiness endpoints.
- Docker Compose, optional NVIDIA GPU override and Kubernetes starter manifests.

## Docker Compose quick start
1. Install Docker Engine and Compose.
2. Copy `.env.private-llm.example` to `.env`; replace the API key with a long random secret.
3. Start and pull the model:

```bash
docker compose --env-file .env -f deploy/private-llm-compose.yml up -d --build
docker compose --env-file .env -f deploy/private-llm-compose.yml exec ollama ollama pull llama3.2:3b
```

For NVIDIA GPU hosts, install NVIDIA Container Toolkit and add `-f deploy/private-llm-gpu.override.yml` to the compose command.

The gateway binds to loopback only. Place a TLS reverse proxy or enterprise ingress in front before remote access.

## API example
```bash
curl http://localhost:8000/v1/chat/completions \
  -H "Authorization: Bearer $GATEWAY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"local-default","messages":[{"role":"user","content":"Explain private LLM deployment."}]}'
```

## Multi-model routing
Set `LLM_MODELS_JSON` to a JSON list of model definitions: `name`, `provider` (`ollama` or `openai_compatible`), `base_url`, `upstream_model`, optional `api_key_env`, and optional input/output cost rates. For upstream authentication, set `api_key_env` to the name of an environment variable holding the secret.

The router never silently fails over across providers: switching providers may change residency, privacy, quality or cost. Implement explicit fallback policy separately if required.

## Kubernetes
Review `deploy/kubernetes/`. Replace the gateway image, inject secrets from a secrets manager, tune resource requests, and add ingress/TLS, network policies, pod security, autoscaling, observability and GPU node scheduling. Model pull/warm-up must be a controlled deployment job.

These manifests are starter examples, not a complete production cluster. Ollama is single-replica until model storage/cache coordination is designed.

## Security and operational limitations
- Shared bearer key and tenant map are local-demo authentication. Replace with verified OIDC/API gateway identity, client-specific credentials, rotation and centralized authorization.
- Rate limits and usage meters are process-local and reset on restart. Use Redis/gateway-native distributed quotas and durable billing storage for multiple replicas.
- Cost estimates depend on configured rates and provider-reported token counts.
- No streaming, embeddings endpoint, reranker, autoscaler, model warm-up controller or durable billing export is included.
- Do not expose Ollama directly to untrusted networks. Restrict east-west traffic and egress.
- Pin image digests and model versions; scan dependencies and images.
- Provider calls are synchronous. Load-test worker concurrency and timeouts before production.

## Verification
Run `pytest -q tests/test_serving_platform.py`. Tests use a stub inference adapter; they do not verify live GPU inference or model quality.
