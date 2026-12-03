import pytest
from capstone.llmops.lifecycle import ModelLifecycle
from capstone.llmops.drift import population_stability_index, drift_status

def test_evaluation_gate_blocks_canary():
    lifecycle = ModelLifecycle()
    lifecycle.stage("tenant-a", "model-x", "v1", {"pass_rate": 0.99})
    with pytest.raises(ValueError):
        lifecycle.promote_canary("tenant-a", "model-x", "v1",
                                 minimum_pass_rate=1.0, mandatory_security_passed=True)
    with pytest.raises(ValueError):
        lifecycle.promote_canary("tenant-a", "model-x", "v1",
                                 minimum_pass_rate=0.9, mandatory_security_passed=False)

def test_canary_stable_routing_promotion_and_rollback():
    lifecycle = ModelLifecycle()
    lifecycle.stage("tenant-a", "model-x", "v1", {"pass_rate": 1.0})
    lifecycle.promote_canary("tenant-a", "model-x", "v1",
                              canary_percent=10, mandatory_security_passed=True)
    # First canary has no production fallback yet; some cohort keys route to canary.
    routed = []
    unavailable = 0
    for i in range(200):
        try:
            routed.append(lifecycle.resolve("tenant-a", "model-x", str(i)))
        except LookupError:
            unavailable += 1
    assert "v1" in routed and unavailable > 0
    lifecycle.promote_production("tenant-a", "model-x", "v1")
    assert lifecycle.resolve("tenant-a", "model-x", "fixed") == "v1"
    lifecycle.stage("tenant-a", "model-x", "v2", {"pass_rate": 1.0})
    lifecycle.promote_canary("tenant-a", "model-x", "v2",
                              canary_percent=100-1, mandatory_security_passed=True)
    assert lifecycle.resolve("tenant-a", "model-x", "cohort") in {"v1", "v2"}
    lifecycle.rollback("tenant-a", "model-x", "v1")
    assert lifecycle.resolve("tenant-a", "model-x", "cohort") == "v1"

def test_tenant_isolation():
    lifecycle = ModelLifecycle()
    lifecycle.stage("tenant-a", "m", "v1", {"pass_rate": 1})
    lifecycle.promote_canary("tenant-a", "m", "v1", mandatory_security_passed=True)
    with pytest.raises(LookupError):
        lifecycle.resolve("tenant-b", "m", "user-1")

def test_psi_and_thresholds():
    reference = [float(i) for i in range(100)]
    stable = [float(i) for i in range(100)]
    shifted = [float(i + 30) for i in range(100)]
    assert population_stability_index(reference, stable) == pytest.approx(0.0)
    assert population_stability_index(reference, shifted) > 0
    assert drift_status(0.02) == "normal"
    assert drift_status(0.15) == "warning"
    assert drift_status(0.3) == "critical"
