"""API-key protected multi-model inference gateway starter.

Identity headers are not accepted as proof of tenant identity. This local example
uses a single shared API key and a tenant key map; production should replace this
with verified OIDC/API-gateway identity and durable distributed quotas.
"""
from __future__ import annotations
import os
import secrets
import time
from collections import defaultdict, deque
from threading import Lock
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from .config import load_models
from .metering import UsageMeter
from .providers import generate, InferenceError
from .router import ModelRouter

class ChatMessage(BaseModel):
    role: str = Field(pattern="^(system|user|assistant)$")
    content: str = Field(min_length=1, max_length=30000)

class ChatRequest(BaseModel):
    model: str | None = None
    messages: list[ChatMessage] = Field(min_length=1, max_length=40)
    temperature: float = Field(default=0.2, ge=0, le=2)

def create_app(router: ModelRouter | None = None, api_key: str | None = None,
               tenant_map: dict[str, str] | None = None, inference=generate,
               lifecycle=None):
    app = FastAPI(title="Private LLM Gateway", version="0.1.0")
    router = router or ModelRouter(load_models(), os.getenv("LLM_DEFAULT_MODEL"))
    expected_key = api_key if api_key is not None else os.getenv("GATEWAY_API_KEY", "")
    tenants = tenant_map if tenant_map is not None else ({expected_key: os.getenv("GATEWAY_TENANT_ID", "development")} if expected_key else {})
    meter = UsageMeter()
    lock = Lock()
    request_times = defaultdict(deque)
    per_minute = int(os.getenv("GATEWAY_REQUESTS_PER_MINUTE", "60"))

    def authenticate(authorization: str | None):
        if not expected_key or not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(401, "Bearer authentication required")
        supplied = authorization[7:]
        if not secrets.compare_digest(supplied, expected_key):
            raise HTTPException(401, "Invalid bearer credential")
        return tenants.get(supplied)

    @app.get("/health/live")
    def live():
        return {"status": "alive"}

    @app.get("/health/ready")
    def ready():
        return {"status": "ready", "configured_models": len(router.models)}

    @app.get("/v1/models")
    def models(authorization: str | None = Header(default=None)):
        tenant = authenticate(authorization)
        if not tenant:
            raise HTTPException(403, "Credential is not mapped to a tenant")
        return {"object": "list", "data": [{"id": name, "object": "model"}
                for name in router.models]}

    @app.post("/v1/chat/completions")
    def chat(body: ChatRequest, authorization: str | None = Header(default=None)):
        tenant = authenticate(authorization)
        if not tenant:
            raise HTTPException(403, "Credential is not mapped to a tenant")
        now = time.monotonic()
        with lock:
            history = request_times[tenant]
            while history and now - history[0] >= 60:
                history.popleft()
            if len(history) >= per_minute:
                raise HTTPException(429, "Tenant request quota exceeded")
            history.append(now)
        deployment_version = None
        requested_model = body.model or router.default_model
        try:
            if lifecycle is not None:
                # The tenant ID is the stable cohort key in this API-key demo.
                # Production should derive a stable subject/account key from verified identity.
                deployment_version = lifecycle.resolve(tenant, requested_model, tenant)
                cfg = router.resolve(f"{requested_model}@{deployment_version}")
            else:
                cfg = router.resolve(requested_model)
        except LookupError as exc:
            raise HTTPException(503, "No active deployment is available for this model") from exc
        except ValueError as exc:
            if lifecycle is not None:
                raise HTTPException(503, "The selected deployment version is not configured on this gateway") from exc
            raise HTTPException(404, str(exc)) from exc
        started = time.perf_counter()
        try:
            result = inference(cfg, [m.model_dump() for m in body.messages],
                               temperature=body.temperature)
        except InferenceError as exc:
            raise HTTPException(502, str(exc)) from exc
        elapsed = int((time.perf_counter() - started) * 1000)
        usage = meter.record(tenant, result["prompt_tokens"], result["completion_tokens"],
                             cfg.input_cost_per_1k, cfg.output_cost_per_1k)
        return {"id": f"chatcmpl-{int(time.time()*1000)}", "object": "chat.completion",
                "model": cfg.name, "choices": [{"index": 0, "message": {
                    "role": "assistant", "content": result["content"]}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": result["prompt_tokens"],
                          "completion_tokens": result["completion_tokens"],
                          "total_tokens": result["prompt_tokens"] + result["completion_tokens"]},
                "x_gateway": {"latency_ms": elapsed, "tenant_usage": usage,
                             "deployment_version": deployment_version}}

    @app.get("/v1/usage")
    def usage(authorization: str | None = Header(default=None)):
        tenant = authenticate(authorization)
        if not tenant:
            raise HTTPException(403, "Credential is not mapped to a tenant")
        return meter.snapshot(tenant)

    return app

app = create_app()
