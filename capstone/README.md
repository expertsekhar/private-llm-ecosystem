# Capstone: Enterprise Knowledge Assistant

## Objective
Build a permission-aware internal knowledge assistant using a private model endpoint, retrieval pipeline, API layer, evaluation and governance controls.

## Milestones
1. Define users, data classes, approved sources and prohibited use.
2. Prepare synthetic or permission-cleared documents.
3. Chunk and index documents; preserve source IDs and access metadata.
4. Retrieve only documents the caller is authorised to see.
5. Generate grounded answers with source references and abstention behaviour.
6. Add API authentication, rate limits, validation and audit events.
7. Evaluate retrieval quality, groundedness, latency and access-control tests.
8. Deploy to a controlled environment and document operations.

## Acceptance tests
- A user cannot retrieve a document outside their access scope.
- The assistant abstains when evidence is insufficient.
- Responses expose source identifiers for verification.
- Retrieved prompt injection cannot override system policy.
- Secrets are not present in logs or repository files.
- Evaluation results and release configuration are versioned.

This is a learning blueprint, not a production-ready system without organisation-specific controls.
