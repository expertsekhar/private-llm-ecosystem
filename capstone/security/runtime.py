"""Fail-closed runtime controls for learning and integration exercises.

These primitives are not a substitute for an OS/container sandbox or an API gateway.
"""
from __future__ import annotations
import os
import re
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Callable, Any

_SECRET_REF = re.compile(r"^[A-Z][A-Z0-9_]{2,127}$")
_SUSPICIOUS_PATTERNS = {
    "instruction_override": re.compile(r"(?i)\b(ignore|disregard|override)\b.{0,80}\b(previous|prior|system|developer)\b"),
    "secret_exfiltration": re.compile(r"(?i)\b(reveal|print|dump|exfiltrate)\b.{0,80}\b(secret|credential|api.?key|password|token)\b"),
    "tool_escalation": re.compile(r"(?i)\b(call|invoke|run|execute)\b.{0,60}\b(shell|terminal|admin|database|delete)\b"),
}

@dataclass(frozen=True)
class PromptAssessment:
    accepted: bool
    flags: tuple[str, ...]
    reason: str

def assess_prompt(text: str, max_chars: int = 12000) -> PromptAssessment:
    """Heuristic signal only; it does not prove a prompt is safe or malicious."""
    if not isinstance(text, str) or not text.strip():
        return PromptAssessment(False, (), "empty_prompt")
    if len(text) > max_chars:
        return PromptAssessment(False, (), "prompt_too_large")
    flags = tuple(name for name, pattern in _SUSPICIOUS_PATTERNS.items()
                  if pattern.search(text))
    # Keep suspicious prompts for policy review rather than claiming a regex solves injection.
    return PromptAssessment(True, flags, "review_required" if flags else "no_heuristic_match")

class SlidingWindowRateLimiter:
    """Thread-safe in-process limiter. Use Redis/API gateway for multi-worker deployments."""
    def __init__(self, limit: int, window_seconds: float) -> None:
        if limit < 1 or window_seconds <= 0:
            raise ValueError("Rate limit and window must be positive")
        self.limit, self.window = limit, window_seconds
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, now: float | None = None) -> bool:
        current = time.monotonic() if now is None else now
        with self._lock:
            events = self._events[key]
            while events and current - events[0] >= self.window:
                events.popleft()
            if len(events) >= self.limit:
                return False
            events.append(current)
            return True

class EnvironmentSecretResolver:
    """Resolve opaque environment-variable references; never log returned values."""
    def resolve(self, reference: str) -> str:
        if not isinstance(reference, str) or not _SECRET_REF.fullmatch(reference):
            raise ValueError("Invalid secret reference")
        value = os.getenv(reference)
        if not value:
            raise KeyError("Secret reference is not configured")
        return value

@dataclass(frozen=True)
class RuntimeDecision:
    allowed: bool
    reason: str
    requires_approval: bool = False

def enforce_tool_execution(*, tool_name: str, tenant_id: str,
                           allowed_tools: set[str],
                           policy: Callable[[str, str, str], dict],
                           approval: Callable[[str, str, str], bool] | None = None,
                           risk: str = "low") -> RuntimeDecision:
    """Check tool allow-list, tenant context, policy and approval before dispatch."""
    if not tenant_id or not tool_name:
        return RuntimeDecision(False, "missing_security_context")
    if tool_name not in allowed_tools:
        return RuntimeDecision(False, "tool_not_allowlisted")
    try:
        result = policy(tenant_id, tool_name, risk)
    except Exception:
        return RuntimeDecision(False, "policy_service_unavailable")
    if not isinstance(result, dict) or result.get("allowed") is not True:
        if isinstance(result, dict) and result.get("requires_approval") is True:
            if approval is None:
                return RuntimeDecision(False, "approval_service_unavailable", True)
            try:
                if approval(tenant_id, tool_name, risk):
                    return RuntimeDecision(True, "approved")
            except Exception:
                pass
            return RuntimeDecision(False, "approval_not_granted", True)
        return RuntimeDecision(False, "policy_denied")
    return RuntimeDecision(True, "policy_allowed")
