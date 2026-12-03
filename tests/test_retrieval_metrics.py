from capstone.evaluation.metrics import recall_at_k, reciprocal_rank, mean_reciprocal_rank

def test_recall_at_k():
    assert recall_at_k(["a", "b", "c"], {"b", "c"}, 2) == 0.5

def test_reciprocal_rank():
    assert reciprocal_rank(["x", "b", "a"], {"a", "b"}) == 0.5

def test_mrr():
    assert mean_reciprocal_rank([(["a"], {"a"}), (["x", "b"], {"b"})]) == 0.75

def test_empty_relevance_and_runs():
    assert recall_at_k(["a"], set(), 3) == 0.0
    assert mean_reciprocal_rank([]) == 0.0
