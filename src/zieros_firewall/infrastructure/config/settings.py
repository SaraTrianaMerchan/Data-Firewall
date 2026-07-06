from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):  # type: ignore[misc]
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+asyncpg://zieros:zieros_dev@localhost:5432/zieros_firewall"
    database_echo: bool = False

    redis_url: str = "redis://localhost:6379/0"

    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_debug: bool = False
    api_key: str = "dev-api-key-change-in-production"

    cors_origins: list[str] = ["http://localhost:3000"]
    max_file_size_bytes: int = 52_428_800

    log_level: str = "INFO"
    log_format: str = "json"

    otel_exporter_otlp_endpoint: str = "http://localhost:4317"
    otel_service_name: str = "zieros-data-firewall"
    metrics_enabled: bool = True

    trust_score_threshold: float = 50.0
    passport_expiry_days: int = 30


settings = Settings()
