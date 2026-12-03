# Enterprise AI observability starter

The JSONL telemetry helper records operation, model, latency, status, token counts, estimated cost and low-risk attributes. It deliberately excludes prompt and completion content. The summary helper aggregates request volume, errors, latency, tokens and estimated cost.

## Example
```python
from capstone.observability.telemetry import JsonlTelemetry, estimate_cost, summarize

logger = JsonlTelemetry("data/telemetry/events.jsonl")
cost = estimate_cost(1200, 300, 0.20, 0.80)  # rates are USD per million tokens
logger.record(operation="rag_query", model="local-llm", latency_ms=430,
              status="ok", input_tokens=1200, output_tokens=300,
              estimated_cost_usd=cost, attributes={"environment": "dev"})
print(summarize("data/telemetry/events.jsonl"))
```

For local models, cost can be reported as zero API spend while separately tracking infrastructure cost per GPU-hour, power, storage and operations. Token counts should come from provider usage metadata where available; do not estimate them silently and present estimates as measured values.

## Production requirements
Use a structured telemetry pipeline, authenticated service identity, protected storage, retention limits, access controls, log rotation, clock synchronisation and alerting. Avoid personal data and content logging by default. Add trace/span correlation across retrieval, model inference and tool execution. Establish SLOs for availability, latency, error rate, cost and quality.

The sample is a local teaching helper, not a monitoring platform or a compliance control.
