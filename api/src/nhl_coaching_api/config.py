"""Configuration via Pydantic Settings from .env."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # GCP
    gcp_project_id: str = ""
    bq_location: str = "US"

    # BigQuery
    bq_silver_dataset: str = "nhl_silver"
    bq_gold_dataset: str = "nhl_gold"

    # API
    api_port: int = 8080
    api_log_level: str = "info"
    api_cors_origins: str = "*"
