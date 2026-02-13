"""Integration test: full Bronze -> Silver -> Gold flow with mocked externals."""

import asyncio
from unittest.mock import patch, MagicMock

import pytest

from nhl_coaching_pipeline.main import main


@pytest.mark.integration
@patch("nhl_coaching_pipeline.main.run_gold")
@patch("nhl_coaching_pipeline.main.run_silver")
@patch("nhl_coaching_pipeline.main.run_bronze")
def test_pipeline_orchestrator_calls_all_layers(
    mock_bronze: MagicMock,
    mock_silver: MagicMock,
    mock_gold: MagicMock,
) -> None:
    async def _bronze(*a, **k):
        return {"leadership_rows": 2, "report_files": 1}

    mock_bronze.side_effect = _bronze
    mock_silver.return_value = {"rows": 2, "run_date": "2025-02-13"}
    mock_gold.return_value = {"rows": 2}

    with patch.dict("os.environ", {"GCS_BRONZE_BUCKET": "b", "GCP_PROJECT_ID": "p"}):
        exit_code = main()
    assert exit_code == 0
    mock_bronze.assert_called_once()
    mock_silver.assert_called_once()
    mock_gold.assert_called_once()
