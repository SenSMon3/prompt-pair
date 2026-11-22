"""Async Ollama API client with streaming thinking/content support."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from backend.config import get_settings

OPTIONS = {"temperature": 0, "seed": 7, "num_predict": 64}


async def list_models() -> dict[str, Any]:
    """Return available Ollama models and online status."""
    settings = get_settings()
    try:
        async with httpx.AsyncClient(trust_env=False, timeout=5.0) as client:
            resp = await client.get(f"{settings.ollama_url}/api/tags")
            resp.raise_for_status()
            payload = resp.json()
            models = payload.get("models", []) if isinstance(payload, dict) else []
            return {
                "online": True,
                "default_model": settings.ollama_default_model,
                "models": models,
            }
    except Exception as exc:
        return {
            "online": False,
            "default_model": settings.ollama_default_model,
            "models": [],
            "error": str(exc),
        }
