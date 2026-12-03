-- Run by pgvector_store.py on initialization; included for review and DBA-managed deployment.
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
CREATE INDEX IF NOT EXISTS rag_chunks_metadata_gin ON rag_chunks USING GIN (metadata);
