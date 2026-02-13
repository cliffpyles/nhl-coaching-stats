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
    gcp_region: str = "us-central1"
    environment: str = "dev"

    # BigQuery
    bq_silver_dataset: str = "nhl_silver"
    bq_gold_dataset: str = "nhl_gold"
    bq_location: str = "US"

    # GCS Bronze
    gcs_bronze_bucket: str = ""

    # NHL API
    nhl_api_base_url: str = "https://api.nhle.com"
    nhl_api_timeout: float = 20.0
    nhl_api_max_concurrency: int = 30
    nhl_api_min_concurrency: int = 5
    nhl_api_max_retries: int = 7
    nhl_api_backoff_min_s: float = 0.25
    nhl_api_backoff_max_s: float = 8.0
    rate_limit_penalty_429: float = 0.65
    rate_limit_penalty_5xx: float = 0.85
    rate_limit_recover_after_s: float = 30.0

    # Pipeline
    pipeline_min_games_threshold: int = 50
    pipeline_archetype_clusters: int = 4
    raw_retention_days: int = 365


# Stat report types matching prototype_analysis (coach leaderboard reports)
STAT_REPORT_TYPES = [
    "summary",
    "goalsforbystrengthgoaliepull",
    "goalsagainstbystrength",
    "penaltykilltime",
    "goalgames",
    "powerplaytime",
    "penalties",
    "shootout",
    "shottype",
    "faceoffpercentages",
    "percentages",
    "scoretrailfirst",
    "outshootoutshotby",
    "leadingtrailing",
    "goalsbyperiod",
    "summaryshooting",
    "powerplay",
    "savePercentage",
    "penaltykill",
    "goalsagainstbystrengthgoaliepull",
    "faceoffwins",
    "goalsforbystrength",
]
