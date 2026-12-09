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


async def stream_chat(
    messages: list[dict[str, str]],
    model: str | None = None,
) -> AsyncIterator[tuple[str, str]]:
    """Stream chat deltas from Ollama `/api/chat` yielding `(field, delta)` tuples."""
    settings = get_settings()
    chosen_model = (model or "").strip() or settings.ollama_default_model
    timeout = httpx.Timeout(connect=5.0, read=120.0, write=15.0, pool=5.0)

    async with httpx.AsyncClient(trust_env=False, timeout=timeout) as client:
        async with client.stream(
            "POST",
            f"{settings.ollama_url}/api/chat",
            json={
                "model": chosen_model,
                "messages": messages,
                "stream": True,
                "options": OPTIONS,
            },
        ) as resp:
            if not resp.is_success:
                raise RuntimeError(f"Ollama HTTP {resp.status_code}")

            async for line in resp.aiter_lines():
                raw = line.strip()
                if not raw:
                    continue
                try:
                    chunk = json.loads(raw)
                except json.JSONDecodeError as exc:
                    raise RuntimeError("invalid JSON in chat stream") from exc
                if (
                    not isinstance(chunk, dict)
                    or type(chunk.get("done", False)) is not bool
                ):
                    raise RuntimeError("invalid chat event")

                if "error" in chunk:
                    raise RuntimeError(str(chunk["error"]))

                msg = chunk.get("message", {})
                if not isinstance(msg, dict) or not all(
                    isinstance(msg.get(k, ""), str) for k in ("thinking", "content")
                ):
                    raise RuntimeError("invalid message in chat stream")
                for field in ("thinking", "content"):
                    if msg.get(field):
                        yield field, msg[field]

                if chunk.get("done"):
                    if chunk.get("done_reason") == "length":
                        raise RuntimeError("generation hit num_predict")
                    return
            raise RuntimeError("chat stream ended without done=true")


async def generate_once(
    prompt: str,
    model: str | None = None,
    system: str | None = None,
) -> dict[str, Any]:
    """Collect one full answer from the Ollama stream."""
    settings = get_settings()
    chosen_model = (model or "").strip() or settings.ollama_default_model
    messages: list[dict[str, str]] = []
    if system and system.strip():
        messages.append({"role": "system", "content": system.strip()})
    messages.append({"role": "user", "content": prompt})

    thinking_parts: list[str] = []
    content_parts: list[str] = []
    async for field, delta in stream_chat(messages, model=chosen_model):
        if field == "thinking":
            thinking_parts.append(delta)
        elif field == "content":
            content_parts.append(delta)

    return {
        "model": chosen_model,
        "content": "".join(content_parts),
        "thinking": "".join(thinking_parts),
    }
