def chunk_text(text: str, chunk_size: int = 700, overlap: int = 100) -> list[str]:
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Require chunk_size > overlap >= 0")
    words = text.split()
    chunks = []
    step = chunk_size - overlap
    for start in range(0, len(words), step):
        chunk = " ".join(words[start:start + chunk_size])
        if chunk:
            chunks.append(chunk)
    return chunks

if __name__ == "__main__":
    sample = "Enterprise AI requires governance, security, evaluation and operations. " * 30
    for i, part in enumerate(chunk_text(sample), 1):
        print(f"Chunk {i}: {part[:120]}...")
