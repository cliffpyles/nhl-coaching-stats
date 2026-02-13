"""Unit tests for coach service (mocked BQ)."""

from unittest.mock import MagicMock

import pytest
from google.cloud.bigquery import Row

from nhl_coaching_api.config import Settings
from nhl_coaching_api.services.coach_service import (
    list_coaches,
    get_coach,
    _row_to_dict,
)


@pytest.mark.unit
def test_row_to_dict() -> None:
    row = MagicMock(spec=Row)
    row.items.return_value = [("a", 1), ("b", "x")]
    assert _row_to_dict(row) == {"a": 1, "b": "x"}


@pytest.mark.unit
def test_list_coaches_returns_total_and_rows(mock_bq: MagicMock, settings: Settings) -> None:
    call_count = [0]

    def side_effect(q, job_config=None):
        r = MagicMock()
        call_count[0] += 1
        if "COUNT" in q:
            r.result.return_value = iter([MagicMock(n=2)])
        else:
            r.result.return_value = iter([
                MagicMock(items=lambda: [("leader_name", "A"), ("rank_overall", 1)]),
                MagicMock(items=lambda: [("leader_name", "B"), ("rank_overall", 2)]),
            ])
        return r

    mock_bq.query.side_effect = side_effect
    rows, total = list_coaches(mock_bq, settings, limit=10, offset=0)
    assert total == 2
    assert len(rows) == 2


@pytest.mark.unit
def test_get_coach_not_found(mock_bq: MagicMock, settings: Settings) -> None:
    mock_bq.query.return_value.result.return_value = iter([])
    out = get_coach(mock_bq, settings, "Name|1|2020-01-01|2023-01-01")
    assert out is None


@pytest.mark.unit
def test_get_coach_bad_id_returns_none(mock_bq: MagicMock, settings: Settings) -> None:
    assert get_coach(mock_bq, settings, "bad") is None
    assert get_coach(mock_bq, settings, "a|b") is None
