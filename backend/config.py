"""Local inference only, no service credentials."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    ollama_url: str
    ollama_default_model: str = "qwen2.5:0.5b"


def get_settings() -> Settings:
    port = int(os.getenv("PAIR_PORT", "11434"))
    if not 1 <= port <= 65535:
        raise ValueError("PAIR_PORT must be between 1 and 65535")
    return Settings(f"http://127.0.0.1:{port}")
