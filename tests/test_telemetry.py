import json
import pytest
from capstone.observability.telemetry import JsonlTelemetry, estimate_cost, summarize

def test_cost_estimate():
    assert estimate_cost(1_000_000, 500_000, 2.0, 4.0) == 4.0

def test_telemetry_records_aggregate_without_content(tmp_path):
    path = tmp_path / "events.jsonl"
    logger = JsonlTelemetry(str(path))
    logger.record(operation="rag", model="local-model", latency_ms=125,
                  status="ok", input_tokens=100, output_tokens=30,
                  estimated_cost_usd=0.01, attributes={"tenant_tier": "internal"})
    event = json.loads(path.read_text())
    assert "prompt" not in event
    assert summarize(str(path))["requests"] == 1
    assert summarize(str(path))["output_tokens"] == 30

def test_rejects_content_fields(tmp_path):
    logger = JsonlTelemetry(str(tmp_path / "events.jsonl"))
    with pytest.raises(ValueError):
        logger.record(operation="rag", model="m", latency_ms=1,
                      status="ok", attributes={"prompt": "sensitive"})

def test_negative_values_rejected():
    with pytest.raises(ValueError):
        estimate_cost(-1, 0, 1, 1)
