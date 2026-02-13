"""Unit tests for analytics service (mocked BQ)."""

from unittest.mock import MagicMock

import pytest

from nhl_coaching_api.config import Settings
from nhl_coaching_api.services.analytics_service import (
    get_rankings,
    list_archetypes,
    get_archetype_coaches,
)


@pytest.mark.unit
def test_get_rankings_returns_rows_and_total(mock_bq: MagicMock, settings: Settings) -> None:
    def side_effect(q, job_config=None):
        r = MagicMock()
        if "COUNT" in q:
            r.result.return_value = iter([MagicMock(n=5)])
        else:
            r.result.return_value = iter([
                MagicMock(items=lambda: [("leader_name", "A"), ("rank_overall", 1)]),
            ])
        return r
    mock_bq.query.side_effect = side_effect
    rows, total = get_rankings(mock_bq, settings, "overall", limit=1)
    assert total == 5
    assert len(rows) == 1


@pytest.mark.unit
def test_list_archetypes_returns_list(mock_bq: MagicMock, settings: Settings) -> None:
    mock_bq.query.return_value.result.return_value = iter([
        MagicMock(items=lambda: [("archetype_id", "Firewagon"), ("name", "Firewagon Hockey"), ("coach_count", 10)]),
    ])
    out = list_archetypes(mock_bq, settings)
    assert len(out) == 1
    assert out[0]["archetype_id"] == "Firewagon"


@pytest.mark.unit
def test_get_archetype_coaches_returns_rows_and_total(mock_bq: MagicMock, settings: Settings) -> None:
    def side_effect(q, job_config=None):
        r = MagicMock()
        if "COUNT" in q:
            r.result.return_value = iter([MagicMock(n=3)])
        else:
            r.result.return_value = iter([
                MagicMock(items=lambda: [("leader_name", "C"), ("archetype", "Structure")]),
            ])
        return r
    mock_bq.query.side_effect = side_effect
    rows, total = get_archetype_coaches(mock_bq, settings, "Structure & Discipline", limit=1)
    assert total == 3
    assert len(rows) == 1
