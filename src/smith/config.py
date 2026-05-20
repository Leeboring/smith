"""Configuration management via environment / .env file."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SMITH_",
        env_file=".env",
        env_file_encoding="utf-8",
    )

    # ── LLM ──────────────────────────────────────────────────────────────
    llm_base_url: str = "https://api.deepseek.com/v1"
    llm_model: str = "deepseek-chat"
    llm_temperature: float = 0.1
    llm_max_tokens: int = 4096
    openai_api_key: str = ""  # DeepSeek uses this as api_key

    # ── Vision model ─────────────────────────────────────────────────────
    vision_base_url: str = "https://api.deepseek.com/v1"
    vision_model: str = "deepseek-chat"

    # ── Embeddings ───────────────────────────────────────────────────────
    embedding_base_url: str = "https://api.deepseek.com/v1"
    embedding_model: str = "text-embedding-3-small"

    # ── Database ─────────────────────────────────────────────────────────
    database_url: str = "sqlite:///./smith.db"

    # ── Vector store ─────────────────────────────────────────────────────
    chroma_persist_dir: str = "./chroma_data"
    chroma_collection_name: str = "hse_knowledge"

    # ── Redis ────────────────────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"

    # ── Server ───────────────────────────────────────────────────────────
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False

    # ── Knowledge base ───────────────────────────────────────────────────
    docs_dir: str = "./data/docs"  # HSE regulations, SOPs, etc.

    # ── Geofence defaults ────────────────────────────────────────────────
    geofence_default_radius_m: float = 50.0

    # ── Alert defaults ───────────────────────────────────────────────────
    alert_cooldown_seconds: int = 300


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
