"""Minimal local vector store for the learning capstone.
Uses Ollama embeddings and JSON persistence. Not intended for concurrent production use.
"""
import json
from pathlib import Path
from typing import Any
import numpy as np
import requests

class OllamaVectorStore:
    def __init__(self, path: str = "data/index/vectors.json",
                 base_url: str = "http://localhost:11434",
                 embedding_model: str = "nomic-embed-text"):
        self.path = Path(path)
        self.base_url = base_url.rstrip("/")
        self.embedding_model = embedding_model
        self.records: list[dict[str, Any]] = []
        if self.path.exists():
            self.records = json.loads(self.path.read_text(encoding="utf-8"))

    def embed(self, text: str) -> list[float]:
        response = requests.post(
            f"{self.base_url}/api/embed",
            json={"model": self.embedding_model, "input": text},
            timeout=120,
        )
        response.raise_for_status()
        vectors = response.json()["embeddings"]
        if not vectors:
            raise ValueError("Embedding endpoint returned no vectors")
        return vectors[0]

    def add(self, text: str, source: str, metadata: dict | None = None) -> None:
        self.records.append({
            "text": text,
            "source": source,
            "metadata": metadata or {},
            "embedding": self.embed(text),
        })
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.records), encoding="utf-8")

    def search(self, query: str, top_k: int = 4) -> list[dict]:
        if top_k < 1:
            raise ValueError("top_k must be at least 1")
        if not self.records:
            return []
        q = np.asarray(self.embed(query), dtype=float)
        scored = []
        for record in self.records:
            v = np.asarray(record["embedding"], dtype=float)
            denom = np.linalg.norm(q) * np.linalg.norm(v)
            score = float(np.dot(q, v) / denom) if denom else 0.0
            scored.append((score, record))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [{"score": score, **record} for score, record in scored[:top_k]]
