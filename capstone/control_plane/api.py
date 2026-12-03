"""OIDC-protected FastAPI façade for the Enterprise AI Control Plane."""
from __future__ import annotations
import os
from pathlib import Path
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from .auth import OIDCAuthenticator, Principal, authenticator_from_env
from .permissions import has_permission
from .store import ControlPlane
from capstone.observability.tenant_store import TelemetryStore

from capstone.llmops.controller import CanaryPolicy, CohortMetrics, analyse_canary
from capstone.llmops.lifecycle import ModelLifecycle

class TelemetryEventInput(BaseModel):
    model: str = Field(min_length=1, max_length=120, pattern="^[A-Za-z0-9_.:@/-]+$")
    operation: str = Field(min_length=1, max_length=80, pattern="^[A-Za-z0-9_.-]+$")
    status: str = Field(min_length=1, max_length=40, pattern="^[A-Za-z0-9_.-]+$")
    latency_ms: float = Field(ge=0, le=3600000)
    input_tokens: int = Field(default=0, ge=0, le=100000000)
    output_tokens: int = Field(default=0, ge=0, le=100000000)
    cost_usd: float = Field(default=0.0, ge=0, le=1000000)
    request_id: str | None = Field(default=None, max_length=128)
    occurred_at: str | None = Field(default=None, max_length=40)
    model_config = {"extra": "forbid"}


class CanaryEvaluationInput(BaseModel):
    baseline: dict
    canary: dict
    minimum_requests: int = 100
    maximum_error_rate_increase: float = 0.02
    maximum_latency_ratio: float = 1.5
    maximum_cost_ratio: float = 1.5
    minimum_quality_pass_rate: float = 0.95


bearer = HTTPBearer(auto_error=False)

class ModelInput(BaseModel):
    model_id: str
    provider: str
    endpoint_ref: str = ""
    status: str = "active"
    metadata: dict = Field(default_factory=dict)

class PromptInput(BaseModel):
    prompt_id: str
    body: str

class AgentInput(BaseModel):
    agent_id: str
    version: str
    model_id: str
    config: dict = Field(default_factory=dict)
    status: str = "draft"

class PolicyInput(BaseModel):
    policy_id: str
    rules: dict
    enabled: bool = True

class ApprovalInput(BaseModel):
    action: str
    payload_summary: str

class DecisionInput(BaseModel):
    decision: str
    reason: str = ""

def get_current_principal(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> Principal:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(401, "Bearer access token required", headers={"WWW-Authenticate": "Bearer"})
    try:
        return authenticator_from_env().authenticate(credentials.credentials)
    except (ValueError, KeyError) as exc:
        raise HTTPException(401, "Invalid bearer token or OIDC configuration",
                            headers={"WWW-Authenticate": "Bearer"}) from exc

def create_app(database_path: str | None = None,
               identity_dependency=get_current_principal) -> FastAPI:
    app = FastAPI(title="Private LLM Ecosystem Control Plane", version="0.2.0")
    cors_origins = [origin.strip() for origin in os.getenv("CONTROL_PLANE_CORS_ORIGINS", "").split(",") if origin.strip()]
    if "*" in cors_origins:
        raise ValueError("Wildcard CORS origins are not permitted for the authenticated control plane")
    app.add_middleware(
        CORSMiddleware, allow_origins=cors_origins,
        allow_credentials=False, allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept"],
    )
    cp = ControlPlane(database_path or os.getenv(
        "CONTROL_PLANE_DATABASE", "data/control_plane/control_plane.sqlite3"))
    app.state.control_plane = cp
    lifecycle_path = os.getenv("LLMOPS_DATABASE") or (str(Path(database_path).with_name("llmops.sqlite3")) if database_path else "data/control_plane/llmops.sqlite3")
    lifecycle = ModelLifecycle(lifecycle_path)
    app.state.lifecycle = lifecycle
    telemetry_path = os.getenv("TELEMETRY_DATABASE") or (str(Path(database_path).with_name("telemetry.sqlite3")) if database_path else "data/control_plane/telemetry.sqlite3")
    telemetry = TelemetryStore(telemetry_path)
    app.state.telemetry = telemetry
    app.state.identity_mode = "injected" if identity_dependency is not get_current_principal else "oidc"

    def principal(ctx: Principal, permission: str) -> None:
        if not has_permission(ctx.roles, permission):
            raise HTTPException(403, "Insufficient permission")

    @app.get("/health")
    def health():
        return {"status": "ok", "authentication": app.state.identity_mode}

    @app.get("/ops/overview")
    def operations_overview(ctx: Principal = Depends(identity_dependency)):
        principal(ctx, "audit:read")
        models_data = cp.list_models(ctx.tenant_id)
        agents_data = cp.list_agents(ctx.tenant_id)
        approvals_data = cp.list_approvals(ctx.tenant_id)
        audit_data = cp.audit_events(ctx.tenant_id, 10)
        deployments = []
        for model in models_data:
            deployments.extend(lifecycle.list_versions(ctx.tenant_id, model["model_id"]))
        return {
            "tenant_id": ctx.tenant_id,
            "inventory": {"models": len(models_data), "agents": len(agents_data),
                          "approvals_pending": sum(a["status"] == "pending" for a in approvals_data),
                          "deployments": len(deployments)},
            "models": models_data, "agents": agents_data,
            "pending_approvals": [a for a in approvals_data if a["status"] == "pending"],
            "deployments": deployments, "recent_audit": audit_data,
        }

    @app.post("/ops/telemetry/events")
    def ingest_telemetry(body: TelemetryEventInput, ctx: Principal = Depends(identity_dependency)):
        principal(ctx, "telemetry:write")
        try:
            return telemetry.record(ctx.tenant_id, body.model_dump())
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    @app.get("/ops/telemetry/summary")
    def telemetry_summary(window_minutes: int = 60, ctx: Principal = Depends(identity_dependency)):
        principal(ctx, "telemetry:read")
        if window_minutes < 1 or window_minutes > 10080:
            raise HTTPException(400, "window_minutes must be between 1 and 10080")
        return telemetry.summary(ctx.tenant_id, window_minutes)

    @app.get("/ops/models/{model_id}/releases")
    def model_releases(model_id: str, ctx: Principal = Depends(identity_dependency)):
        principal(ctx, "audit:read")
        if not any(m["model_id"] == model_id for m in cp.list_models(ctx.tenant_id)):
            raise HTTPException(404, "Model not found in this tenant")
        return lifecycle.list_versions(ctx.tenant_id, model_id)

    @app.post("/ops/canary/evaluate")
    def canary_evaluate(body: CanaryEvaluationInput, ctx: Principal = Depends(identity_dependency)):
        principal(ctx, "models:write")
        try:
            baseline = CohortMetrics(**body.baseline)
            canary = CohortMetrics(**body.canary)
            policy = CanaryPolicy(
                minimum_requests=body.minimum_requests,
                maximum_error_rate_increase=body.maximum_error_rate_increase,
                maximum_latency_ratio=body.maximum_latency_ratio,
                maximum_cost_ratio=body.maximum_cost_ratio,
                minimum_quality_pass_rate=body.minimum_quality_pass_rate,
            )
            return analyse_canary(baseline, canary, policy)
        except (TypeError, ValueError) as exc:
            raise HTTPException(400, f"Invalid canary evaluation input: {exc}") from exc

    @app.get("/models")
    def models(ctx: Principal = Depends(identity_dependency)):
        principal(ctx, "models:read")
        return cp.list_models(ctx.tenant_id)

    @app.post("/models")
    def register_model(body: ModelInput, ctx: Principal = Depends(identity_dependency)):
        principal(ctx, "models:write")
        cp.register_model(ctx.tenant_id, ctx.actor_id, **body.model_dump())
        return {"status": "registered"}

    @app.post("/prompts")
    def publish_prompt(body: PromptInput, ctx: Principal = Depends(identity_dependency)):
        principal(ctx, "prompts:write")
        version = cp.publish_prompt(ctx.tenant_id, ctx.actor_id, body.prompt_id, body.body)
        return {"prompt_id": body.prompt_id, "version": version}

    @app.get("/prompts/{prompt_id}")
    def get_prompt(prompt_id: str, version: int | None = None,
                   ctx: Principal = Depends(identity_dependency)):
        principal(ctx, "prompts:read")
        result = cp.get_prompt(ctx.tenant_id, prompt_id, version)
        if not result:
            raise HTTPException(404, "Prompt not found")
        return result

    @app.post("/agents")
    def register_agent(body: AgentInput, ctx: Principal = Depends(identity_dependency)):
        principal(ctx, "agents:write")
        try:
            cp.register_agent(ctx.tenant_id, ctx.actor_id, **body.model_dump())
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        return {"status": "registered"}

    @app.get("/agents")
    def agents(ctx: Principal = Depends(identity_dependency)):
        principal(ctx, "agents:read")
        return cp.list_agents(ctx.tenant_id)

    @app.put("/policies")
    def set_policy(body: PolicyInput, ctx: Principal = Depends(identity_dependency)):
        principal(ctx, "policies:write")
        cp.set_policy(ctx.tenant_id, ctx.actor_id, body.policy_id, body.rules, body.enabled)
        return {"status": "updated"}

    @app.post("/policies/{policy_id}/evaluate")
    def evaluate_policy(policy_id: str, action: str, risk: str = "low",
                        ctx: Principal = Depends(identity_dependency)):
        principal(ctx, "policy:evaluate")
        return cp.evaluate_policy(ctx.tenant_id, policy_id, action, risk)

    @app.post("/approvals")
    def request_approval(body: ApprovalInput, ctx: Principal = Depends(identity_dependency)):
        principal(ctx, "approvals:request")
        approval_id = cp.request_approval(ctx.tenant_id, ctx.actor_id, body.action, body.payload_summary)
        return {"approval_id": approval_id, "status": "pending"}

    @app.get("/approvals")
    def approvals(ctx: Principal = Depends(identity_dependency)):
        principal(ctx, "approvals:read")
        return cp.list_approvals(ctx.tenant_id)

    @app.post("/approvals/{approval_id}/decision")
    def decide(approval_id: str, body: DecisionInput,
               ctx: Principal = Depends(identity_dependency)):
        principal(ctx, "approvals:decide")
        try:
            pending = next((item for item in cp.list_approvals(ctx.tenant_id)
                            if item["approval_id"] == approval_id), None)
            if pending and pending["requester"] == ctx.actor_id:
                raise HTTPException(403, "Requesters cannot approve their own actions")
            cp.decide_approval(ctx.tenant_id, ctx.actor_id, approval_id, body.decision, body.reason)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        return {"status": body.decision}

    @app.get("/audit")
    def audit(limit: int = 100, ctx: Principal = Depends(identity_dependency)):
        principal(ctx, "audit:read")
        return cp.audit_events(ctx.tenant_id, limit)

    return app
