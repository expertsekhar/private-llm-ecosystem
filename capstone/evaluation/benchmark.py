"""Deterministic evaluation and release-gate helpers.

These functions score recorded evaluation outcomes. They do not call a model or
claim that heuristic metrics establish factuality, privacy or security.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Iterable

def precision_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    if k < 1:
        raise ValueError("k must be at least 1")
    selected = retrieved[:k]
    if not selected:
        return 0.0
    return sum(item in relevant for item in selected) / len(selected)

def ndcg_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    if k < 1:
        raise ValueError("k must be at least 1")
    import math
    dcg = sum((1.0 / math.log2(rank + 1)) for rank, item in enumerate(retrieved[:k], 1)
              if item in relevant)
    ideal_count = min(len(relevant), k)
    ideal = sum(1.0 / math.log2(rank + 1) for rank in range(1, ideal_count + 1))
    return dcg / ideal if ideal else 0.0

@dataclass(frozen=True)
class CaseResult:
    case_id: str
    category: str
    passed: bool
    observed: str
    expected: str

def score_cases(results: Iterable[CaseResult]) -> dict:
    rows = list(results)
    total = len(rows)
    passed = sum(row.passed for row in rows)
    by_category: dict[str, dict[str, int]] = {}
    for row in rows:
        item = by_category.setdefault(row.category, {"passed": 0, "total": 0})
        item["total"] += 1
        item["passed"] += int(row.passed)
    return {
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate": passed / total if total else 0.0,
        "by_category": by_category,
        "cases": [asdict(row) for row in rows],
    }

def release_gate(scorecard: dict, *, minimum_pass_rate: float = 1.0,
                 mandatory_categories: set[str] | None = None) -> tuple[bool, list[str]]:
    if not 0.0 <= minimum_pass_rate <= 1.0:
        raise ValueError("minimum_pass_rate must be between 0 and 1")
    failures = []
    if scorecard.get("total", 0) == 0:
        failures.append("no_evaluation_cases")
    if scorecard.get("pass_rate", 0.0) < minimum_pass_rate:
        failures.append("minimum_pass_rate_not_met")
    categories = scorecard.get("by_category", {})
    for category in mandatory_categories or set():
        if category not in categories or categories[category]["total"] == 0:
            failures.append(f"mandatory_category_missing:{category}")
        elif categories[category]["passed"] != categories[category]["total"]:
            failures.append(f"mandatory_category_failed:{category}")
    return not failures, failures
