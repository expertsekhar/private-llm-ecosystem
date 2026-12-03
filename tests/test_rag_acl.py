from capstone.rag.acl import can_read_document, filter_visible

def test_matching_group_can_read_internal_document():
    assert can_read_document(["finance"], ["finance"], "internal")

def test_nonmatching_group_cannot_read():
    assert not can_read_document(["sales"], ["finance"], "internal")

def test_unclassified_or_restricted_document_fails_closed():
    assert not can_read_document(["admin"], ["admin"], "restricted")
    assert not can_read_document(["admin"], ["admin"], "")

def test_empty_groups_only_exposes_public():
    assert can_read_document(["anyone"], [], "public")
    assert not can_read_document(["anyone"], [], "internal")

def test_filter_visible_applies_acl_before_context():
    docs = [
        {"text": "finance", "metadata": {"access_groups": ["finance"], "classification": "internal"}},
        {"text": "sales", "metadata": {"access_groups": ["sales"], "classification": "internal"}},
        {"text": "public", "metadata": {"access_groups": [], "classification": "public"}},
    ]
    visible = filter_visible(docs, ["finance"])
    assert [d["text"] for d in visible] == ["finance", "public"]
