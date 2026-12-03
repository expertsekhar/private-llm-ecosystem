# pgvector and document access control

## Local database
Set a strong local password, then run:
```bash
export POSTGRES_PASSWORD='replace-with-a-local-secret'
docker compose -f deploy/pgvector-compose.yml up -d
export DATABASE_URL='postgresql://private_llm:replace-with-a-local-secret@localhost:5432/private_llm'
pip install 'psycopg[binary]>=3.2,<4' 'pgvector>=0.3,<1'
```

Initialize the table by creating `PgVectorStore()` from `capstone.rag.pgvector_store`.

## Access-control contract
Each chunk metadata record must contain:
- `classification`: for example public, internal or restricted
- `access_groups`: list of authorised group identifiers

The query's group list must come from authenticated identity claims on the server. Never accept arbitrary group membership from the end-user request. Apply filters inside the database query before content is returned to the model.

## Production hardening
The example is a teaching baseline. Validate vector dimensions and model identity, use database roles with least privilege, enforce TLS, rotate credentials, add row-level security where appropriate, test group revocation and cross-tenant isolation, and audit access. Review query plans and indexes at scale. Restricted classifications are denied by default in this sample.
