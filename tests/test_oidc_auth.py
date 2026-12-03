import pytest
import jwt
from capstone.control_plane.auth import OIDCAuthenticator

class FakeKey:
    key = "public-key"

class FakeJwks:
    def get_signing_key_from_jwt(self, token):
        return FakeKey()

def test_authenticator_maps_verified_claims(monkeypatch):
    auth = OIDCAuthenticator("https://issuer.example", "api://control", "https://issuer.example/keys")
    auth.jwks = FakeJwks()
    def fake_decode(*args, **kwargs):
        return {"iss":"https://issuer.example", "aud":"api://control",
                "sub":"subject", "oid":"actor-1", "tid":"tenant-1",
                "roles":["operator"], "exp":9999999999, "iat":1}
    monkeypatch.setattr(jwt, "decode", fake_decode)
    principal = auth.authenticate("signed.jwt.value")
    assert principal.tenant_id == "tenant-1"
    assert principal.actor_id == "actor-1"
    assert principal.roles == frozenset({"operator"})

def test_authenticator_rejects_invalid_token(monkeypatch):
    auth = OIDCAuthenticator("https://issuer.example", "api://control", "https://issuer.example/keys")
    auth.jwks = FakeJwks()
    def fail(*args, **kwargs):
        raise jwt.InvalidTokenError("bad signature")
    monkeypatch.setattr(jwt, "decode", fail)
    with pytest.raises(ValueError):
        auth.authenticate("bad.token")
