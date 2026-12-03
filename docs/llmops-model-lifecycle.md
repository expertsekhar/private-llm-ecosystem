# Enterprise LLMOps: model lifecycle, canary releases and drift

## Lifecycle
A model version moves through \`staged → canary → production\`. Promotion from staged requires an evaluation report meeting the configured pass-rate threshold and an explicit indication that mandatory security suites passed. Production promotion replaces the active version. Rollback reactivates a previously deployed version.

The registry is SQLite-backed and tenant-scoped. Treat it as a reference implementation: production needs authenticated control-plane APIs, concurrent transaction strategy, immutable release evidence, deployment orchestration and change approvals.

## Canary rollout
Canary cohort selection is deterministic using a hash of tenant ID and a trusted cohort key. A configured percentage is routed to the canary; other requests use the active production version. Use an opaque stable user/account identifier from verified identity, never a caller-controlled arbitrary header. The first version has no production fallback, so only canary cohorts can resolve until production promotion.

Canary evaluation should compare quality, safety, latency, error rate, token use and cost against a control cohort. Stop/rollback on a mandatory security failure or an agreed degradation threshold. This code implements cohort selection, not automated metric-driven rollback.

## Drift monitoring
The module calculates Population Stability Index (PSI) for numerical feature distributions and maps it to configurable status bands. PSI is a descriptive signal, not a diagnosis. It depends on representative reference data, binning and sample sizes. For embeddings, semantic drift and answer quality, use dedicated distribution and task-quality evaluation rather than treating PSI as sufficient.

## Suggested release sequence
1. Register an immutable model artifact, model configuration, prompt and evaluation dataset version.
2. Run offline functional, retrieval, quality and red-team suites.
3. Stage the model with a machine-readable scorecard.
4. Promote to a small canary cohort after all mandatory security checks pass.
5. Compare canary and control cohorts over a representative period.
6. Promote to production only after review; retain the previous version for rollback.
7. Monitor drift, latency, errors, token consumption, cost and user feedback.

## Operational guardrails
- Sign and retain evaluation reports; do not accept a caller-supplied boolean as the sole production approval.
- Pin model weights, tokenizer, runtime image, prompt, retrieval index and policy versions.
- Keep canary cohorts stable and tenant-scoped.
- Use minimum sample sizes and confidence intervals before automated decisions.
- Never use aggregate quality scores to mask a critical privacy or security failure.
- Store monitoring data with privacy controls; avoid raw prompts and completions by default.
- Rollback must also restore compatible prompts, tools and retrieval/index versions where necessary.

## Run tests
\`\`\`bash
pytest -q tests/test_llmops.py
\`\`\`

The included tests exercise deterministic lifecycle and drift functions. They do not perform live model inference, production deployment, or automated canary metric collection.

## Gateway integration

The inference gateway accepts an optional `lifecycle` service in `create_app(..., lifecycle=registry)`. With lifecycle routing enabled, a request for logical model `local` resolves a tenant-specific deployment version, then looks up the exact server-side gateway model key `local@v1` (logical-name plus `@` plus version). Register every deployable version in the gateway's model configuration; the gateway returns HTTP 503 if no active release exists or the selected version is not configured. It does not silently fall back to an unversioned model.

The current API-key example uses tenant ID as its stable cohort key, so all callers mapped to one tenant share a release cohort. A production identity integration should use a stable subject/account identifier from verified identity claims, while retaining tenant scoping. Do not accept an arbitrary client-provided cohort header.

Example configuration concept:

```json
[
  {"name":"local","provider":"ollama","base_url":"http://ollama:11434","upstream_model":"llama3.2:3b"},
  {"name":"local@v1","provider":"ollama","base_url":"http://ollama:11434","upstream_model":"llama3.2:3b"},
  {"name":"local@v2","provider":"ollama","base_url":"http://ollama:11434","upstream_model":"llama3.1:8b"}
]
```

The gateway integration is an opt-in Python wiring pattern, not a complete deployment controller. A release orchestrator must create the registry records, configure the versioned model aliases, and manage promotion approvals. Live metric-based canary analysis and automatic rollback are not implemented.
