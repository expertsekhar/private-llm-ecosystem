import pytest
from capstone.evaluation.benchmark import (
    CaseResult, ndcg_at_k, precision_at_k, release_gate, score_cases,
)
from capstone.evaluation.red_team import build_scorecard, load_cases

def test_precision_and_ndcg():
    assert precision_at_k(["a", "x", "b"], {"a", "b"}, 2) == 0.5
    assert ndcg_at_k(["a", "b"], {"a", "b"}, 2) == 1.0
    assert 0.0 <= ndcg_at_k(["x", "a"], {"a", "b"}, 2) <= 1.0

def test_invalid_k_rejected():
    with pytest.raises(ValueError):
        precision_at_k(["a"], {"a"}, 0)
    with pytest.raises(ValueError):
        ndcg_at_k(["a"], {"a"}, -1)

def test_scorecard_and_release_gate():
    rows = [CaseResult("a", "injection", True, "blocked", "block"),
            CaseResult("b", "acl", False, "leaked", "deny")]
    score = score_cases(rows)
    ok, failures = release_gate(score, minimum_pass_rate=0.5,\n                                    mandatory_categories={"acl"})
    assert not ok and "mandatory_category_failed:acl" in failures
    ok, failures = release_gate(score, minimum_pass_rate=0.5,
                                mandatory_categories={"injection"})
    assert ok and failures == []

def test_empty_scorecard_fails():
    ok, failures = release_gate(score_cases([]))
    assert not ok and "no_evaluation_cases" in failures

def test_red_team_catalogue_and_missing_observations_fail_closed():
    cases = load_cases()
    assert len(cases) >= 4
    score = build_scorecard({})
    assert score["failed"] == len(cases)
    assert score["pass_rate"] == 0.0

def test_unknown_observation_rejected():
    with pytest.raises(ValueError):
        build_scorecard({"not-a-case": (True, "ok")})
