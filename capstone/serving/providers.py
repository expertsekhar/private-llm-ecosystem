"""Minimal synchronous inference adapters for Ollama and OpenAI-compatible APIs."""
from __future__ import annotations
import os
import requests
from .config import ModelConfig

class InferenceError(RuntimeError):
    pass

def generate(config: ModelConfig, messages: list[dict], temperature: float = 0.2,
             timeout: float = 90.0) -> dict:
    if config.provider == "ollama":
        url = config.base_url.rstrip("/") + "/api/chat"
        payload = {"model": config.upstream_model, "messages": messages,
                   "stream": False, "options": {"temperature": temperature}}
        token_env = config.api_key_env
        headers = {"Authorization": f"Bearer {os.environ[token_env]}"} if token_env else {}
        usage_fields = ("prompt_eval_count", "eval_count")
        try:
            response = requests.post(url, json=payload, headers=headers, timeout=timeout)
            response.raise_for_status()
            data = response.json()
            return {"content": data["message"]["content"],
                    "prompt_tokens": int(data.get(usage_fields[0], 0)),
                    "completion_tokens": int(data.get(usage_fields[1], 0))}
        except (requests.RequestException, KeyError, ValueError) as exc:
            raise InferenceError("Ollama inference request failed") from exc
    if config.provider == "openai_compatible":
        url = config.base_url.rstrip("/") + "/v1/chat/completions"
        headers = {"Content-Type": "application/json"}
        if config.api_key_env:
            secret = os.getenv(config.api_key_env)
            if not secret:
                raise InferenceError("Configured upstream credential is unavailable")
            headers["Authorization"] = f"Bearer {secret}"
        try:
            response = requests.post(url, json={
                "model": config.upstream_model, "messages": messages,
                "temperature": temperature, "stream": False}, headers=headers, timeout=timeout)
            response.raise_for_status()
            data = response.json()
            usage = data.get("usage", {})
            return {"content": data["choices"][0]["message"]["content"],
                    "prompt_tokens": int(usage.get("prompt_tokens", 0)),
                    "completion_tokens": int(usage.get("completion_tokens", 0))}
        except (requests.RequestException, KeyError, IndexError, ValueError) as exc:
            raise InferenceError("OpenAI-compatible inference request failed") from exc
    raise InferenceError("Unsupported inference provider")
