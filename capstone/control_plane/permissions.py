"""Central role-to-permission mapping for control-plane routes."""
ROLE_PERMISSIONS = {
    "viewer": {"models:read", "agents:read", "prompts:read", "approvals:read", "audit:read", "policy:evaluate", "telemetry:read"},
    "operator": {"models:read", "agents:read", "prompts:read", "prompts:write",
                 "agents:write", "approvals:read", "approvals:request", "audit:read", "policy:evaluate", "telemetry:read", "telemetry:write"},
    "reviewer": {"models:read", "agents:read", "prompts:read", "approvals:read",
                 "approvals:decide", "audit:read", "policy:evaluate"},
    "admin": {"*"},
}

def has_permission(roles: frozenset[str], permission: str) -> bool:
    return any("*" in ROLE_PERMISSIONS.get(role, set()) or
               permission in ROLE_PERMISSIONS.get(role, set()) for role in roles)
