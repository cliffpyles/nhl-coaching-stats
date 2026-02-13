"""Shared pytest fixtures for pipeline tests."""

import json
from pathlib import Path

import pandas as pd
import pytest

from nhl_coaching_pipeline.config import Settings

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture
def settings() -> Settings:
    return Settings(
        gcp_project_id="test-project",
        gcs_bronze_bucket="test-bucket",
        bq_silver_dataset="nhl_silver",
        bq_gold_dataset="nhl_gold",
        pipeline_min_games_threshold=50,
        pipeline_archetype_clusters=4,
    )


@pytest.fixture
def sample_leadership() -> dict:
    path = FIXTURES_DIR / "leadership.json"
    return json.loads(path.read_text())


@pytest.fixture
def sample_summary_stats() -> dict:
    path = FIXTURES_DIR / "summary_stats.json"
    return json.loads(path.read_text())


@pytest.fixture
def sample_silver_df() -> pd.DataFrame:
    """Minimal silver-like DataFrame with merge keys and a few stat columns."""
    return pd.DataFrame([
        {
            "leader_name": "Coach One",
            "leader_team_id": 1,
            "tenure_start": "2020-01-01",
            "tenure_end": "2023-06-30",
            "summary.games_played": 200,
            "summary.point_pct": 0.58,
            "summary.goals_for_per_game": 3.2,
            "summary.goals_against_per_game": 2.8,
            "summary.power_play_pct": 0.22,
            "summary.penalty_kill_pct": 0.81,
            "percentages.sat_pct": 0.52,
            "penalties.net_penalties_per60": 0.5,
            "savePercentage.save_pct": 0.912,
        },
        {
            "leader_name": "Coach Two",
            "leader_team_id": 2,
            "tenure_start": "2021-07-01",
            "tenure_end": "2024-12-31",
            "summary.games_played": 150,
            "summary.point_pct": 0.57,
            "summary.goals_for_per_game": 3.0,
            "summary.goals_against_per_game": 2.9,
            "summary.power_play_pct": 0.20,
            "summary.penalty_kill_pct": 0.79,
            "percentages.sat_pct": 0.48,
            "penalties.net_penalties_per60": -0.2,
            "savePercentage.save_pct": 0.905,
        },
    ])
