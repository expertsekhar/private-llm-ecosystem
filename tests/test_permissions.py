from capstone.control_plane.permissions import has_permission

def test_roles_are_separated():
    assert has_permission(frozenset({"admin"}), "models:write")
    assert has_permission(frozenset({"operator"}), "prompts:write")
    assert has_permission(frozenset({"reviewer"}), "approvals:decide")
    assert not has_permission(frozenset({"reviewer"}), "prompts:write")
    assert not has_permission(frozenset({"operator"}), "approvals:decide")
    assert has_permission(frozenset({"viewer"}), "audit:read")
    assert not has_permission(frozenset({"viewer"}), "policies:write")
