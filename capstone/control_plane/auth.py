"""OIDC/JWT bearer authentication for the control-plane API.

Configure OIDC_ISSUER, OIDC_AUDIENCE and OIDC_JWKS_URL. The verifier validates
signature, issuer, audience and expiry. Tenant and role claims are mapped only
from the verified token; never trust caller-supplied identity headers.
"""
from __future__ import annotations
import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Any
import jwt
from jwt import PyJWKClient

@dataclass(frozen=True)
class Principal:
    tenant_id: str
    actor_id: str
    roles: frozenset[str]

class OIDCAuthenticator:
    def __init__(self, issuer: str, audience: str, jwks_url: str,
                 tenant_claim: str = "tid", roles_claim: str = "roles",
                 actor_claim: str = "oid") -> None:
        if not all((issuer, audience, jwks_url)):
            raise ValueError("OIDC issuer, audience and JWKS URL are required")
        self.issuer, self.audience = issuer, audience
        self.tenant_claim, self.roles_claim, self.actor_claim = tenant_claim, roles_claim, actor_claim
        self.jwks = PyJWKClient(jwks_url)

    def authenticate(self, token: str) -> Principal:
        try:
            signing_key = self.jwks.get_signing_key_from_jwt(token)
            claims: dict[str, Any] = jwt.decode(
                token, signing_key.key, algorithms=["RS256", "ES256"],
                audience=self.audience, issuer=self.issuer,
                options={"require": ["exp", "iat", "iss", "aud", "sub"]},
            )
        except jwt.PyJWTError as exc:
            raise ValueError("Invalid or expired bearer token") from exc
        tenant = claims.get(self.tenant_claim)
        actor = claims.get(self.actor_claim) or claims.get("sub")
        raw_roles = claims.get(self.roles_claim, [])
        if isinstance(raw_roles, str):
            raw_roles = [raw_roles]
        if not isinstance(raw_roles, list) or not tenant or not actor:
            raise ValueError("Required tenant, actor or role claims are missing")
        roles = frozenset(str(role).lower() for role in raw_roles)
        if not roles.intersection({"admin", "operator", "reviewer", "viewer"}):
            raise ValueError("No recognised control-plane role")
        return Principal(str(tenant), str(actor), roles)

@lru_cache(maxsize=1)
def authenticator_from_env() -> OIDCAuthenticator:
    return OIDCAuthenticator(
        issuer=os.environ["OIDC_ISSUER"],
        audience=os.environ["OIDC_AUDIENCE"],
        jwks_url=os.environ["OIDC_JWKS_URL"],
        tenant_claim=os.getenv("OIDC_TENANT_CLAIM", "tid"),
        roles_claim=os.getenv("OIDC_ROLES_CLAIM", "roles"),
        actor_claim=os.getenv("OIDC_ACTOR_CLAIM", "oid"),
    )
