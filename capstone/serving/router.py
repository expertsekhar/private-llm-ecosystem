"""Small explicit model router; no automatic data-based provider fallback."""
from __future__ import annotations
from .config import ModelConfig

class ModelRouter:
    def __init__(self, models: dict[str, ModelConfig], default_model: str | None = None):
        if not models:
            raise ValueError("At least one model must be configured")
        self.models = dict(models)
        self.default_model = default_model or next(iter(models))
        if self.default_model not in self.models:
            raise ValueError("Default model is not configured")

    def resolve(self, requested: str | None) -> ModelConfig:
        name = requested or self.default_model
        try:
            return self.models[name]
        except KeyError as exc:
            raise ValueError("Requested model is not in the server-side allow-list") from exc
