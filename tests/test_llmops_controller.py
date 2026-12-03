import pytest
from capstone.llmops.controller import (
    CanaryPolicy, CohortMetrics, analyse_canary, evaluate_and_rollback,
)
from capstone.llmops.lifecycle import ModelLifecycle

def metrics(requests=200, errors=2, latency=100, cost=1.0, quality=0.99, security=0):
    return CohortMetrics(requests, errors, latency, cost, quality, security)

def test_healthy_canary_requires_human_promotion():
    result = analyse_canary(metrics(), metrics(errors=3))
    assert result["status"] == "healthy"
    assert result["recommended_action"] == "manual_promotion_review"

def test_insufficient_sample_holds():
    result = analyse_canary(metrics(requests=20), metrics(requests=20))
    assert result["recommended_action"] == "hold"

@pytest.mark.parametrize("candidate,reason", [
    (metrics(security=1), "mandatory_security_failure"),
    (metrics(errors=30), "error_rate_regression"),
    (metrics(latency=200), "latency_regression"),
    (metrics(cost=2.0), "cost_regression"),
    (metrics(quality=0.8), "quality_below_threshold"),
])
def test_critical_canary_signals(candidate, reason):
    result = analyse_canary(metrics(), candidate)
    assert result["recommended_action"] == "rollback"
    assert reason in result["reasons"]

def test_evaluate_triggers_controlled_rollback():
    lifecycle = ModelLifecycle()
    lifecycle.stage("t", "m", "v1", {"pass_rate": 1.0})
    lifecycle.promote_canary("t", "m", "v1", mandatory_security_passed=True)
    lifecycle.promote_production("t", "m", "v1")
    lifecycle.stage("t", "m", "v2", {"pass_rate": 1.0})
    lifecycle.promote_canary("t", "m", "v2", mandatory_security_passed=True)
    report = evaluate_and_rollback(
        lifecycle, tenant="t", model="m", canary_version="v2",
        baseline_version="v1", baseline=metrics(),
        canary=metrics(security=1))
    assert report["rollback"]["performed"] is True
    assert lifecycle.resolve("t", "m", "cohort") == "v1"

def test_bad_metrics_rejected():
    with pytest.raises(ValueError):
        analyse_canary(metrics(errors=300), metrics())
