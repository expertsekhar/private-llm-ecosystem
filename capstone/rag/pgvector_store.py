"""PostgreSQL + pgvector store with metadata-based access filtering.

Requires PostgreSQL with the pgvector extension and psycopg 3.
This sample filters by access-group metadata in SQL before returning context.
For production, derive user_groups from verified identity claims, never request JSON.
"""
from __future__ import annotations
import json
import os
from typing import Any
import psycopg
from pgvector.psycopg import register_vector

SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS rag_chunks (
    id BIGSERIAL PRIMARY KEY,
    source TEXT NOT NULL,
    chunk_no INTEGER NOT NULL,
    content TEXT NOT NULL,
    embedding vector NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(source, chunk_no)
);
CREATE INDEX IF NOT EXISTS rag_chunks_metadata_gin
    ON rag_chunks USING GIN (metadata);
"""

class PgVectorStore:
    def __init__(self, dsn: str | None = None) -> None:
        self.dsn = dsn or os.environ["DATABASE_URL"]
        with psycopg.connect(self.dsn) as conn:
            register_vector(conn)
            conn.execute(SCHEMA)

    def add(self, source: str, chunk_no: int, content: str,
            embedding: list[float], metadata: dict[str, Any]) -> None:
        if not metadata.get("classification"):
            raise ValueError("Document classification is required")
        with psycopg.connect(self.dsn) as conn:
            register_vector(conn)
            conn.execute(
                """INSERT INTO rag_chunks(source, chunk_no, content, embedding, metadata)
                   VALUES (%s, %s, %s, %s, %s)
                   ON CONFLICT(source, chunk_no) DO UPDATE SET
                     content=EXCLUDED.content, embedding=EXCLUDED.embedding,
                     metadata=EXCLUDED.metadata""",
                (source, chunk_no, content, embedding, json.dumps(metadata)),
            )

    def search(self, query_embedding: list[float], user_groups: list[str],
               top_k: int = 5, allowed_classifications: list[str] | None = None) -> list[dict]:
        if top_k < 1 or top_k > 100:
            raise ValueError("top_k must be between 1 and 100")
        if not user_groups:
            return []
        classifications = allowed_classifications or ["public", "internal"]
        sql = """
            SELECT source, chunk_no, content, metadata,
                   1 - (embedding <=> %s) AS score
            FROM rag_chunks
            WHERE metadata->>'classification' = ANY(%s)
              AND (
                metadata->'access_groups' = '[]'::jsonb
                AND metadata->>'classification' = 'public'
                OR metadata->'access_groups' ?| %s
              )
            ORDER BY embedding <=> %s
            LIMIT %s
        """
        with psycopg.connect(self.dsn) as conn:
            register_vector(conn)
            rows = conn.execute(sql, (query_embedding, classifications,
                                      user_groups, query_embedding, top_k)).fetchall()
        return [{"source": r[0], "chunk": r[1], "text": r[2],
                 "metadata": r[3], "score": float(r[4])} for r in rows]
