# Private LLM Ecosystem
### Companion repository for *Private LLM Ecosystem: A Practical Guide to Building, Deploying and Governing Enterprise AI*
**Author:** Satya Sekhar Das Mandal

Practical labs, reference architectures, runnable starter projects, deployment examples, evaluation patterns and an enterprise capstone.

## Learning path
1. Foundations and model selection
2. Local inference with Ollama
3. Enterprise RAG and vector search
4. Fine-tuning and adapters
5. Secure model serving
6. Agents, tools and orchestration
7. Evaluation, observability and LLMOps
8. Governance, risk and compliance
9. Enterprise integration
10. End-to-end capstone

## Repository map
- `labs/` — chapter-aligned hands-on exercises
- `examples/` — runnable starter examples
- `capstone/` — enterprise knowledge assistant blueprint
- `architectures/` — Mermaid architecture diagrams
- `deploy/` — Docker deployment examples
- `docs/` — setup, security, troubleshooting and contribution guidance

## Quick start
Requirements: Python 3.11+, Git, Docker, and [Ollama](https://ollama.com/) for local inference.

```bash
git clone https://github.com/expertsekhar/private-llm-ecosystem.git
cd private-llm-ecosystem
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
ollama pull llama3.2:3b
python examples/01_local_inference/chat.py
```

Start the API with Docker Compose:
```bash
docker compose -f deploy/docker-compose.yml up --build
```
Then visit `http://localhost:8000/docs`.

## Book alignment
See [docs/book-to-repository-map.md](docs/book-to-repository-map.md) for mapping across all 26 chapters.

## Safety and production readiness
These are educational reference implementations, not production security certification. Before production use, add enterprise identity, secrets management, network controls, data classification, audit retention, threat modelling, load testing, backup/restore, legal review and organisation-specific governance.

## Licence
Original code is MIT licensed. Model weights, datasets, libraries and third-party assets remain subject to their own licences.
