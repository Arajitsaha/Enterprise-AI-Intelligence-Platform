from src.text_chunker import chunk_text

def test_empty_text():
    assert chunk_text("") == []

def test_chunks_have_overlap():
    chunks = chunk_text("abcdefghij", chunk_size=6, chunk_overlap=2)
    assert chunks == ["abcdef", "efghij"]
