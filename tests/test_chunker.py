from capstone.rag.chunker import chunk_text

def test_chunker_overlap():
    assert chunk_text("one two three four five six", chunk_size=3, overlap=1) == [
        "one two three", "three four five", "five six"
    ]

def test_chunker_rejects_invalid_overlap():
    import pytest
    with pytest.raises(ValueError):
        chunk_text("hello", chunk_size=3, overlap=3)
