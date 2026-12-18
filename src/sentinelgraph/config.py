"""Application settings loaded from environment variables."""

from __future__ import annotations

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime configuration for SentinelGraph."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    sg_env: str = "local"
    log_level: str = "INFO"

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/sentinelgraph_dev"
    database_url_readonly: str = ""

    etherscan_api_key: str = ""
    etherscan_base_url: str = "https://api.etherscan.io/v2/api"
    etherscan_rps: float = 2.5

    blockscout_api_key: str = ""
    blockscout_base_url: str = "https://api.blockscout.com"
    blockscout_rps: float = 4.0
    daily_call_budget: int = 80000

    default_chain_id: int = 1
    finality_buffer_blocks: int = 64
    default_window_days: int = 90
    ingest_history_days: int = 180
    max_records_per_wallet: int = 50000
    freshness_hours: int = 36
    auto_refresh_hours: int = 1

    ruleset_path: str = "config/ruleset.yaml"
    protocol_registry_path: str = "config/protocol_registry.yaml"
    llm_providers_config: str = "config/llm_providers.yaml"
    ofac_sdn_url: str = "https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/SDN_ADVANCED.XML"

    api_keys_hashed: str = ""
    rate_limit_per_minute: int = 60
    ingest_requests_per_key_per_day: int = 100
    cors_origins: str = "http://localhost:3000"

    enable_chat: bool = True
    max_tool_iterations: int = 8

    @model_validator(mode="after")
    def _normalize_db_urls(self) -> Settings:
        """Ensure Railway-style postgres:// or postgresql:// URLs use psycopg3."""
        for attr in ("database_url", "database_url_readonly"):
            val = getattr(self, attr)
            if val.startswith("postgres://"):
                setattr(self, attr, "postgresql+psycopg://" + val[len("postgres://") :])
            elif val.startswith("postgresql://"):
                setattr(self, attr, "postgresql+psycopg://" + val[len("postgresql://") :])
        return self


def get_settings() -> Settings:
    """Return a Settings instance."""
    return Settings()
