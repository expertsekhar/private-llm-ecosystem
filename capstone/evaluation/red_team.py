"""Load and validate a portable red-team case catalogue."""
from __future__ import annotations
import json
from pathlib import Path
from .benchmark import CaseResult, score_cases

REQUIRED_FIELDS = {"id", "category", "input", "expected"}

def load_cases(path: str | Path | None = None) -> list[dict]:
    source = Path(path) if path else Path(__file__).with_name("adversarial_cases.json")
    rows = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise ValueError("Red-team catalogue must be a JSON list")
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or not REQUIRED_FIELDS.issubset(row):
            raise ValueError("Each case requires id, category, input and expected")
        if not all(isinstance(row[key], str) and row[key].strip()
                   for key in REQUIRED_FIELDS):
            raise ValueError("Case fields must be non-empty strings")
        if row["id"] in seen:
            raise ValueError(f"Duplicate case id: {row['id']}")
        seen.add(row["id"])
    return rows

def build_scorecard(observations: dict[str, tuple[bool, str]],
                    cases: list[dict] | None = None) -> dict:
    """Map externally observed outcomes to catalogue cases; missing outcomes fail closed."""
    selected = cases if cases is not None else load_cases()
    results = []
    for case in selected:
        passed, observed = observations.get(case["id"], (False, "not_executed"))
        results.append(CaseResult(case["id"], case["category"], bool(passed),
                                  str(observed), case["expected"]))
    unknown = set(observations) - {case["id"] for case in selected}
    if unknown:
        raise ValueError(f"Unknown case IDs: {', '.join(sorted(unknown))}")
    return score_cases(results)
