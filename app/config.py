"""App configuration — Pydantic Settings reads .env and environment."""
from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT = Path(__file__).parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Server
    host: str = "127.0.0.1"
    port: int = 8787
    app_env: str = "dev"

    # DB
    db_url: str = f"sqlite:///{(ROOT / 'data' / 'app.db').as_posix()}"

    # AI
    anthropic_api_key: str = ""
    model_opus: str = "claude-opus-4-6"
    model_haiku: str = "claude-haiku-4-5-20251001"

    # Tenancy / monetization
    default_tier: str = "solo"
    feature_flags: str = ""
    redact_sensitive: bool = False

    # Pricing (cents per million tokens) — for cost display; adjust to current rates
    opus_cost_in_per_mtok: int = 1500   # $15/M input
    opus_cost_out_per_mtok: int = 7500  # $75/M output
    haiku_cost_in_per_mtok: int = 80    # $0.80/M input (approximate)
    haiku_cost_out_per_mtok: int = 400  # $4/M output
    cache_discount: float = 0.10         # cached reads billed at ~10% of base input

    @property
    def ai_mode(self) -> bool:
        return bool(self.anthropic_api_key.strip())

    @property
    def flags(self) -> set[str]:
        return {f.strip() for f in self.feature_flags.split(",") if f.strip()}


settings = Settings()
