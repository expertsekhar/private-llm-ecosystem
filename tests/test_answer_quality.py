from capstone.evaluation.quality import citation_coverage, lexical_context_overlap, contains_abstention

def test_citation_coverage():
    answer = "The retention period is 30 days. [policy.txt] Access is role based. [security.txt]"
    assert citation_coverage(answer, ["policy.txt", "security.txt"]) == 1.0

def test_context_overlap_is_bounded():
    score = lexical_context_overlap("Finance policy retention period", "Finance policy sets retention period")
    assert 0.0 <= score <= 1.0
    assert score > 0.5

def test_abstention_detection():
    assert contains_abstention("I could not find supporting information.")
    assert not contains_abstention("The policy sets a 30-day period.")
