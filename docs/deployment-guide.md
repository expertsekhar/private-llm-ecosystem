# Deployment guide

## Local development
Use Python 3.11+, a virtual environment and Ollama. Keep `.env` out of version control.

## Container notes
The Compose example starts Ollama and the API. Pull the required generation and embedding models inside the Ollama container before using the RAG lab. Model weights are not included in this repository.

## Before production
- Replace demo API-key authentication with enterprise identity and short-lived credentials.
- Put services behind TLS and a managed API gateway.
- Apply network segmentation and outbound egress restrictions.
- Use a managed secrets store and key rotation.
- Replace JSON vector persistence with a supported vector database and backups.
- Enforce document ACL filters before retrieval.
- Add rate limits, quotas, abuse controls and request size limits.
- Add health checks, metrics, tracing, alerting and incident runbooks.
- Run security, privacy, load and disaster-recovery tests.
