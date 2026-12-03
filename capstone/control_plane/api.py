"""FastAPI façade for the teaching control plane.

Authentication is intentionally an integration seam: production deployments must
replace the demo headers with verified OIDC/JWT claims and server-side tenant roles.
"""
from __future__ import annotations
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from .store import ControlPlane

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

def create_app(database_path: str = "data/control_plane/control_plane.sqlite3") -> FastAPI:
    app = FastAPI(title="Private LLM Ecosystem Control Plane", version="0.1.0")
    cp = ControlPlane(database_path)
    app.state.control_plane = cp

    def identity(x_tenant_id: str = Header(...), x_actor_id: str = Header(...),
                 x_actor_role: str = Header(...)) -> tuple[str, str, str]:
        # DEMO ONLY: headers are caller-controlled. Replace with trusted identity middleware.
        if x_actor_role not in {"admin", "operator", "reviewer", "viewer"}:
            raise HTTPException(403, "Unknown role")
        return x_tenant_id, x_actor_id, x_actor_role

    def require(role: str, actual: str) -> None:
        hierarchy = {"viewer": 0, "operator": 1, "reviewer": 1, "admin": 2}
        if hierarchy[actual] < hierarchy[role]:
            raise HTTPException(403, "Insufficient role")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/models")
    def models(ctx=__import__("fastapi").Depends(identity)):
        return cp.list_models(ctx[0])

    @app.post("/models")
    def register_model(body: ModelInput, ctx=__import__("fastapi").Depends(identity)):
        require("admin", ctx[2])
        cp.register_model(ctx[0], ctx[1], **body.model_dump())
        return {"status": "registered"}

    @app.post("/prompts")
    def publish_prompt(body: PromptInput, ctx=__import__("fastapi").Depends(identity)):
        require("operator", ctx[2])
        version = cp.publish_prompt(ctx[0], ctx[1], body.prompt_id, body.body)
        return {"prompt_id": body.prompt_id, "version": version}

    @app.get("/prompts/{prompt_id}")
    def get_prompt(prompt_id: str, version: int | None = None,
                   ctx=__import__("fastapi").Depends(identity)):
        result = cp.get_prompt(ctx[0], prompt_id, version)
        if not result:
            raise HTTPException(404, "Prompt not found")
        return result

    @app.post("/agents")
    def register_agent(body: AgentInput, ctx=__import__("fastapi").Depends(identity)):
        require("operator", ctx[2])
        try:
            cp.register_agent(ctx[0], ctx[1], **body.model_dump())
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        return {"status": "registered"}

    @app.get("/agents")
    def agents(ctx=__import__("fastapi").Depends(identity)):
        return cp.list_agents(ctx[0])

    @app.put("/policies")
    def set_policy(body: PolicyInput, ctx=__import__("fastapi").Depends(identity)):
        require("admin", ctx[2])
        cp.set_policy(ctx[0], ctx[1], body.policy_id, body.rules, body.enabled)
        return {"status": "updated"}

    @app.post("/policies/{policy_id}/evaluate")
    def evaluate_policy(policy_id: str, action: str, risk: str = "low",
                        ctx=__import__("fastapi").Depends(identity)):
        return cp.evaluate_policy(ctx[0], policy_id, action, risk)

    @app.post("/approvals")
    def request_approval(body: ApprovalInput, ctx=__import__("fastapi").Depends(identity)):
        require("operator", ctx[2])
        approval_id = cp.request_approval(ctx[0], ctx[1], body.action, body.payload_summary)
        return {"approval_id": approval_id, "status": "pending"}

    @app.get("/approvals")
    def approvals(ctx=__import__("fastapi").Depends(identity)):
        return cp.list_approvals(ctx[0])

    @app.post("/approvals/{approval_id}/decision")
    def decide(approval_id: str, body: DecisionInput, ctx=__import__("fastapi").Depends(identity)):
        require("reviewer", ctx[2])
        try:
            cp.decide_approval(ctx[0], ctx[1], approval_id, body.decision, body.reason)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        return {"status": body.decision}

    @app.get("/audit")
    def audit(limit: int = 100, ctx=__import__("fastapi").Depends(identity)):
        return cp.audit_events(ctx[0], limit)

    return app
