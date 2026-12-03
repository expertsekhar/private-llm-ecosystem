"""In-memory usage and cost accounting; export to durable billing storage in production."""
from __future__ import annotations
from collections import defaultdict
from threading import Lock

class UsageMeter:
    def __init__(self):
        self._lock = Lock()
        self._totals = defaultdict(lambda: {"requests": 0, "prompt_tokens": 0,
                                            "completion_tokens": 0, "estimated_cost": 0.0})

    def record(self, tenant: str, prompt_tokens: int, completion_tokens: int,
               input_rate: float, output_rate: float) -> dict:
        if min(prompt_tokens, completion_tokens, input_rate, output_rate) < 0:
            raise ValueError("Usage and rates must be non-negative")
        cost = prompt_tokens * input_rate / 1000 + completion_tokens * output_rate / 1000
        with self._lock:
            row = self._totals[tenant]
            row["requests"] += 1
            row["prompt_tokens"] += prompt_tokens
            row["completion_tokens"] += completion_tokens
            row["estimated_cost"] += cost
            return dict(row)

    def snapshot(self, tenant: str) -> dict:
        with self._lock:
            return dict(self._totals[tenant])
