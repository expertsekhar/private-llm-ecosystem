"""Ingest .txt files from a directory into the local Ollama vector store."""
import argparse
from pathlib import Path
from .chunker import chunk_text
from .store import OllamaVectorStore

def ingest(directory: str, store: OllamaVectorStore) -> int:
    count = 0
    for path in sorted(Path(directory).glob("*.txt")):
        content = path.read_text(encoding="utf-8")
        for index, chunk in enumerate(chunk_text(content), start=1):
            store.add(chunk, source=path.name, metadata={"chunk": index})
            count += 1
    return count

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", nargs="?", default="data/sample_docs")
    args = parser.parse_args()
    vector_store = OllamaVectorStore()
    print(f"Indexed {ingest(args.directory, vector_store)} chunks")
