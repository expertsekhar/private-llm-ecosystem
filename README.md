# Private LLM Ecosystem
### Companion repository for *Private LLM Ecosystem: A Practical Guide to Building, Deploying and Governing Enterprise AI*
**Author:** Satya Sekhar Das Mandal

Practical labs, reference architectures, runnable starter projects, deployment examples, evaluation patterns and an enterprise capstone.

## Learning path
1. Foundations and model selection
2. Local inference with Ollama
3. Enterprise RAG and vector search
4. Fine-tuning and adapters
5. Secure model serving
6. Agents, tools and orchestration
7. Evaluation, observability and LLMOps
8. Governance, risk and compliance
9. Enterprise integration
10. End-to-end capstone

## Repository map
- `labs/` — chapter-aligned hands-on exercises
- `examples/` — runnable starter examples
- `capstone/` — enterprise knowledge assistant blueprint
- `architectures/` — Mermaid architecture diagrams
- `deploy/` — Docker deployment examples
- `docs/` — setup, security, troubleshooting and contribution guidance

## Quick start
Requirements: Python 3.11+, Git, and [Ollama](https://ollama.com/) for local inference.

```bash
git clone https://github.com/expertsekhar/private-llm-ecosystem.git
cd private-llm-ecosystem
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```

Run local chat:
```bash
python examples/01_local_inference/chat.py
```

Run the RAG capstone:
```bash
python -m capstone.rag.ingest data/sample_docs
python -m capstone.rag.ask
```

Run the bounded agent demo:
```bash
python -m capstone.agent.demo
pytest -q tests/test_agent_runtime.py
```

Run unit tests:
```bash
pytest -q
```

## PostgreSQL + pgvector RAG option
See [docs/pgvector-and-access-control.md](docs/pgvector-and-access-control.md) for setup. Start PostgreSQL with `docker compose -f deploy/pgvector-compose.yml up -d`, set `DATABASE_URL`, then initialize `PgVectorStore` from `capstone.rag.pgvector_store`. The pgvector example supports classification and access-group filters in SQL. Group claims must come from authenticated server-side identity, not user input.

## Retrieval evaluation
See [capstone/evaluation/README.md](capstone/evaluation/README.md) for Recall@k and MRR starter metrics. These evaluate retrieval ranking only, not answer correctness or safety.

Start the API gateway:
```bash
uvicorn examples.02_secure_api.app:app --reload
```
Then visit `http://localhost:8000/docs` and provide the `X-API-Key` header using the value in your local `.env` file.


## Enterprise AI observability and quality evaluation

See [capstone/observability/README.md](capstone/observability/README.md) for privacy-conscious JSONL telemetry, latency/error/token aggregation and configurable token-cost estimates. See [capstone/evaluation/quality.md](capstone/evaluation/quality.md) for citation coverage, lexical context overlap and abstention screening. These quality checks are heuristics, not proof of factuality. Adversarial evaluation examples are in [capstone/evaluation/adversarial_cases.json](capstone/evaluation/adversarial_cases.json).


## Enterprise AI Control Plane

A FastAPI + SQLite reference service now demonstrates tenant-scoped model and agent registries, immutable prompt versions, policy decisions, human approvals and audit events. See [capstone/control_plane/README.md](capstone/control_plane/README.md) and the [control-plane architecture](docs/enterprise-ai-control-plane.md).

Run locally:
\`\`\`bash
uvicorn capstone.control_plane.api:create_app --factory --reload
\`\`\`

The control-plane API now validates OIDC/JWT bearer tokens against configured issuer, audience and JWKS values. Tenant, actor and role context comes from verified token claims. See [identity and access management](docs/identity-and-access-management.md) and `.env.control-plane.example`. Runtime policy enforcement and production hardening remain deployment responsibilities.

## Enterprise AI evaluation and red teaming

See [docs/evaluation-and-red-team.md](docs/evaluation-and-red-team.md) for retrieval metrics, answer-quality checks, a 12-case adversarial catalogue, evaluation scorecards and mandatory-category release gates. The scorecard consumes observed test outcomes; it does not automatically prove model safety or factuality.

## Enterprise AI runtime security

See [docs/runtime-security.md](docs/runtime-security.md) for the runtime security execution path, fail-closed tool authorization, prompt-risk triage, rate limiting, secret references, tool isolation requirements and production checklist. The code examples are educational primitives; prompt scanning is heuristic, rate limiting is single-process, and real tool isolation requires separate hardened workers or containers.

## Book alignment
See [docs/book-to-repository-map.md](docs/book-to-repository-map.md) for the 26-chapter mapping.

## Safety and production readiness
These are educational reference implementations, not production security certification. The JSON vector store is a single-user learning example, and the API-key gateway is not enterprise identity. Before production use, complete identity-provider claim validation, secrets management, network controls, data classification, document ACL enforcement, audit retention, threat modelling, load testing, backup/restore, legal review and organisation-specific governance.

## Licence
Original code is MIT licensed. Model weights, datasets, libraries and third-party assets remain subject to their own licences.

## Enterprise Private LLM Deployment Platform

A runnable serving starter is in [capstone/serving](capstone/serving/), with an OpenAI-compatible chat API, Ollama and private OpenAI-compatible model adapters, server-side model routing, demo tenant quotas and usage estimates. See [deployment guide](docs/private-llm-deployment-platform.md), [Docker Compose](deploy/private-llm-compose.yml), [GPU override](deploy/private-llm-gpu.override.yml) and [Kubernetes manifests](deploy/kubernetes/).

Quick start:
```bash
cp .env.private-llm.example .env
# Replace GATEWAY_API_KEY with a strong random secret
docker compose --env-file .env -f deploy/private-llm-compose.yml up -d --build
docker compose --env-file .env -f deploy/private-llm-compose.yml exec ollama ollama pull llama3.2:3b
```

The included authentication, quota and metering are local reference implementations. Replace them with verified identity, distributed quotas and durable billing before production.


## Enterprise LLMOps and model lifecycle

The [LLMOps module](capstone/llmops/) adds a tenant-scoped model-version registry, evaluation-gated staging-to-canary promotion, stable cohort routing, production promotion and rollback. It also includes a numerical PSI drift indicator. See [model lifecycle and drift guide](docs/llmops-model-lifecycle.md) and [LLMOps tests](tests/test_llmops.py).

These are reference components: canary routing is not wired into the serving gateway yet, drift calculation is not connected to live telemetry, and promotion's security-pass input must be backed by signed evaluation evidence and approval workflows before production use.


## Lifecycle-aware inference routing

The serving gateway can now optionally resolve logical model names through the LLMOps lifecycle registry and route to explicitly configured versioned model keys (for example, `local@v1`). It fails closed when there is no active release or a version is not configured. See the [gateway integration guide](docs/llmops-model-lifecycle.md#gateway-integration). This wiring does not yet provide automated metric-driven canary analysis or rollback.

## Evidence-based canary controller

The [canary controller](capstone/llmops/controller.py) compares baseline and candidate metrics for security failures, quality, error rate, p95 latency, cost and sample sufficiency. Critical regressions can trigger a controlled rollback to a specified baseline version; healthy results recommend **manual promotion review** rather than silently promoting a model. See [controller guide](docs/llmops-canary-controller.md) and [controller tests](tests/test_llmops_controller.py). A trusted telemetry pipeline and authenticated release-control service must supply metrics and invoke the controller; live monitoring ingestion is not included.

## Enterprise AI Operations Console

The OIDC-protected control plane now exposes tenant-scoped operational overview, model release inventory and canary evaluation APIs. See [Operations Console guide](docs/enterprise-ai-operations-console.md). The overview intentionally excludes global telemetry until event attribution is tenant-safe; canary evaluation provides a recommendation and does not itself promote or roll back a release.

## Visual Enterprise AI Operations Dashboard

A responsive browser dashboard is available in [`dashboard/`](dashboard/). Preview it locally with `python -m http.server 8081 --directory dashboard`, then select **Preview demo**. To connect to a deployed control plane, configure the exact dashboard origin in `CONTROL_PLANE_CORS_ORIGINS` and provide a short-lived OIDC access token. See the [dashboard setup and security guide](dashboard/README.md). The dashboard currently shows tenant-scoped inventory, pending approvals, model releases and audit activity; it deliberately does not expose non-tenant-attributed telemetry.


## Tenant-aware runtime telemetry

The control plane now accepts structured, tenant-attributed runtime metrics at `POST /ops/telemetry/events` and provides windowed summaries at `GET /ops/telemetry/summary`. The Operations Dashboard displays request volume, success rate, average/p95 latency, token totals and estimated cost. Tenant identity comes from verified authentication, and content-bearing or unknown fields are rejected. The serving gateway still requires a trusted producer/exporter to emit events. See [tenant runtime telemetry](docs/tenant-runtime-telemetry.md).
