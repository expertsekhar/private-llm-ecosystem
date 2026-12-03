"""Environment-driven serving configuration with safe defaults."""
from __future__ import annotations
import json
import os
from dataclasses import dataclass

@dataclass(frozen=True)
class ModelConfig:
    name: str
    provider: str
    base_url: str
    upstream_model: str
    api_key_env: str = ""
    input_cost_per_1k: float = 0.0
    output_cost_per_1k: float = 0.0

def load_models(raw: str | None = None) -> dict[str, ModelConfig]:
    raw = raw if raw is not None else os.getenv("LLM_MODELS_JSON", "")
    if not raw:
        return {"local-default": ModelConfig(
            name="local-default", provider="ollama",
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            upstream_model=os.getenv("OLLAMA_MODEL", "llama3.2:3b"))}
    rows = json.loads(raw)
    if not isinstance(rows, list) or not rows:
        raise ValueError("LLM_MODELS_JSON must be a non-empty JSON list")
    models = {}
    for row in rows:
        cfg = ModelConfig(**row)
        if cfg.name in models or cfg.provider not in {"ollama", "openai_compatible"}:
            raise ValueError("Duplicate model name or unsupported provider")
        if not cfg.base_url.startswith(("http://", "https://")):
            raise ValueError("Model base_url must be HTTP(S)")
        if cfg.input_cost_per_1k < 0 or cfg.output_cost_per_1k < 0:
            raise ValueError("Model costs cannot be negative")
        models[cfg.name] = cfg
    return models
