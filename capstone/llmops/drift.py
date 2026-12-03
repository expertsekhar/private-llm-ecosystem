"""Lightweight numerical drift indicators for monitored feature distributions."""
from __future__ import annotations
import math

def population_stability_index(reference: list[float], current: list[float],
                               bins: int = 10, epsilon: float = 1e-6) -> float:
    if len(reference) < 2 or len(current) < 2 or bins < 2:
        raise ValueError("At least two values per sample and two bins are required")
    if any(not math.isfinite(x) for x in reference + current):
        raise ValueError("Samples must contain finite numeric values")
    low, high = min(reference), max(reference)
    if low == high:
        return 0.0 if all(x == low for x in current) else float("inf")
    edges = [low + (high - low) * i / bins for i in range(bins + 1)]
    def proportions(values):
        counts = [0] * bins
        for value in values:
            idx = min(bins - 1, max(0, next((i for i in range(bins)
                if edges[i] <= value < edges[i + 1]), bins - 1)))
            counts[idx] += 1
        total = len(values)
        return [(count / total if count else epsilon) for count in counts]
    ref = proportions(reference)
    cur = proportions(current)
    return sum((c - r) * math.log(c / r) for r, c in zip(ref, cur))

def drift_status(psi: float, *, warning: float = 0.1, critical: float = 0.25) -> str:
    if warning < 0 or critical < warning:
        raise ValueError("Thresholds must satisfy 0 <= warning <= critical")
    if psi >= critical:
        return "critical"
    if psi >= warning:
        return "warning"
    return "normal"
