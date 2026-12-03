# Evidence-based LLMOps canary controller

This module compares baseline and canary cohort summaries and produces a machine-readable release decision.

## Signals
- Security failures: any observed mandatory security failure is a critical rollback signal.
- Quality: canary pass rate below the configured floor is critical.
- Reliability: error-rate increase over baseline is compared with a configured tolerance.
- Performance: p95 latency ratio is compared with baseline.
- Economics: cost per 1,000 requests is compared with baseline.
- Sample sufficiency: both cohorts must meet a minimum request count before a healthy canary can be recommended for promotion.

## Actions
- \`hold\`: insufficient evidence; keep observing.
- \`rollback\`: critical signal; the integrated function invokes lifecycle rollback to the named baseline version.
- \`manual_promotion_review\`: observed metrics meet configured thresholds. The module deliberately does not promote automatically; a human release approver must review evidence.

## Use

\`\`\`python
from capstone.llmops.controller import (
    CanaryPolicy, CohortMetrics, evaluate_and_rollback,
)

baseline = CohortMetrics(1200, 12, 180, 0.80, 0.985)
canary = CohortMetrics(250, 2, 190, 0.84, 0.98)
report = evaluate_and_rollback(
    lifecycle,
    tenant="tenant-a",
    model="assistant",
    canary_version="2026.12.03",
    baseline_version="2026.11.20",
    baseline=baseline,
    canary=canary,
    policy=CanaryPolicy(minimum_requests=100),
)
print(report["recommended_action"], report["reasons"])
\`\`\`

## Important production boundary

This is a decision engine, not a live monitoring agent. A trusted telemetry pipeline must aggregate baseline and canary metrics and call the evaluator. The code does not scrape production metrics, infer quality from raw answers, or run scheduled checks. Metrics must be calculated over comparable time windows and cohorts. Quality/security measurements should come from versioned evaluation suites and incident signals, not unverified client claims.

The automatic rollback helper is intentionally limited to a known baseline version and should run behind authenticated release-control permissions, durable audit logging, approval policy and deployment orchestration. It does not restore prompt, index, policy or runtime artifacts; production rollback must restore the entire compatible release bundle. Validate thresholds, minimum sample sizes and confidence intervals for your workload before enabling automated action.
