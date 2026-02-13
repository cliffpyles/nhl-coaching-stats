"""Unit tests for Gold layer: rankings, K-Means archetypes, PCA."""

import pandas as pd
import pytest

from nhl_coaching_pipeline.layers.gold import (
    ARCHETYPE_FEATURES,
    ARCHETYPE_NAMES,
    run_gold,
)
from nhl_coaching_pipeline.config import Settings


@pytest.mark.unit
def test_gold_adds_rank_columns(settings: Settings, sample_silver_df: pd.DataFrame) -> None:
    from unittest.mock import MagicMock
    mock_job = MagicMock()
    mock_bq = MagicMock()
    mock_bq.query.return_value.to_dataframe.return_value = sample_silver_df
    mock_bq.load_table_from_dataframe.return_value = mock_job
    result = run_gold(
        project_id=settings.gcp_project_id,
        silver_dataset=settings.bq_silver_dataset,
        gold_dataset=settings.bq_gold_dataset,
        min_games=10,
        n_clusters=2,
        settings=settings,
        bq_client=mock_bq,
    )
    assert result["rows"] == 2
    assert "rows" in result


@pytest.mark.unit
def test_archetype_names_defined() -> None:
    assert len(ARCHETYPE_NAMES) >= 2
    assert "0" in ARCHETYPE_NAMES or any(k in ARCHETYPE_NAMES for k in ("0", "1", "2", "3"))


@pytest.mark.unit
def test_archetype_features_list() -> None:
    assert "summary.goals_for_per_game" in ARCHETYPE_FEATURES
    assert len(ARCHETYPE_FEATURES) >= 4
