# Lab 05 — Secure model serving

1. Run the FastAPI gateway in `examples/02_secure_api/`.
2. Set a strong `API_KEY` in `.env`.
3. Start `uvicorn examples.02_secure_api.app:app --reload` from the repository root.
4. Call `/generate` with `X-API-Key`.
5. Test invalid keys, oversized prompts and model timeouts.

Production requires enterprise identity, secrets management, TLS, rate limits, audit controls and network segmentation.
