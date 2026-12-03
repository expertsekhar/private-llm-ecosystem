# Lab 03 — Runnable local RAG

## Prerequisites
- Ollama running locally
- Python dependencies installed
- Models: `ollama pull llama3.2:3b` and `ollama pull nomic-embed-text`

## Run
From the repository root:

```bash
python -m capstone.rag.ingest data/sample_docs
python -m capstone.rag.ask
```

The example chunks text files, creates embeddings through Ollama, stores vectors locally and retrieves similar chunks before generation.

## Experiments
- Change chunk size and overlap in `capstone/rag/chunker.py`.
- Compare top-k values.
- Add a document and re-run ingestion.
- Ask a question not answered by the sample corpus and observe abstention behaviour.

## Limitations
This starter uses a JSON file for simplicity. It does not implement multi-user isolation, document-level ACL enforcement, robust incremental re-indexing, encrypted storage or production-grade vector database operations. Do not ingest confidential documents into this demo.
