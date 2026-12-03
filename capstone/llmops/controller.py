"""Evidence-based canary analysis and guarded automatic rollback."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

@dataclass(frozen=True)
class CohortMetrics:
    requests: int
    errors: int
    p95_latency_ms: float
    cost_per_1k_requests: float
    quality_pass_rate: float
    security_failures: int = 0

    def validate(self) -> None:
        if self.requests < 0 or self.errors < 0 or self.errors > self.requests:
            raise ValueError("Invalid request/error counts")
        if self.p95_latency_ms < 0 or self.cost_per_1k_requests < 0:
            raise ValueError("Latency and cost cannot be negative")
        if not 0 <= self.quality_pass_rate <= 1 or self.security_failures < 0:
            raise ValueError("Invalid quality rate or security failure count")

@dataclass(frozen=True)
class CanaryPolicy:
    minimum_requests: int = 100
    maximum_error_rate_increase: float = 0.02
    maximum_latency_ratio: float = 1.5
    maximum_cost_ratio: float = 1.5
    minimum_quality_pass_rate: float = 0.95

    def validate(self) -> None:
        if self.minimum_requests < 1:
            raise ValueError("minimum_requests must be positive")
        if min(self.maximum_error_rate_increase, self.maximum_latency_ratio,
               self.maximum_cost_ratio) < 0:
            raise ValueError("Comparison thresholds cannot be negative")
        if not 0 <= self.minimum_quality_pass_rate <= 1:
            raise ValueError("minimum_quality_pass_rate must be between 0 and 1")

def analyse_canary(baseline: CohortMetrics, canary: CohortMetrics,
                   policy: CanaryPolicy = CanaryPolicy()) -> dict:
    baseline.validate()
    canary.validate()
    policy.validate()
    checks = []
    if canary.security_failures:
        checks.append("mandatory_security_failure")
    if canary.quality_pass_rate < policy.minimum_quality_pass_rate:
        checks.append("quality_below_threshold")
    if canary.requests >= policy.minimum_requests and baseline.requests >= policy.minimum_requests:
        base_error = baseline.errors / baseline.requests
        canary_error = canary.errors / canary.requests
        if canary_error - base_error > policy.maximum_error_rate_increase:
            checks.append("error_rate_regression")
        if baseline.p95_latency_ms > 0 and canary.p95_latency_ms / baseline.p95_latency_ms > policy.maximum_latency_ratio:
            checks.append("latency_regression")
        if baseline.cost_per_1k_requests > 0 and canary.cost_per_1k_requests / baseline.cost_per_1k_requests > policy.maximum_cost_ratio:
            checks.append("cost_regression")
    enough_data = (baseline.requests >= policy.minimum_requests and
                   canary.requests >= policy.minimum_requests)
    if checks:
        action, status = "rollback", "critical"
    elif not enough_data:
        action, status = "hold", "insufficient_data"
    else:
        action, status = "manual_promotion_review", "healthy"
    return {
        "status": status, "recommended_action": action,
        "reasons": checks, "enough_data": enough_data,
        "baseline": asdict(baseline), "canary": asdict(canary),
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
    }

def evaluate_and_rollback(lifecycle, *, tenant: str, model: str,
                          canary_version: str, baseline_version: str,
                          baseline: CohortMetrics, canary: CohortMetrics,
                          policy: CanaryPolicy = CanaryPolicy()) -> dict:
    """Evaluate a canary and automatically roll back only on critical evidence."""
    report = analyse_canary(baseline, canary, policy)
    if report["recommended_action"] == "rollback":
        lifecycle.rollback(tenant, model, baseline_version)
        report["rollback"] = {
            "performed": True, "restored_version": baseline_version,
            "failed_version": canary_version,
        }
    else:
        report["rollback"] = {"performed": False}
    return report
