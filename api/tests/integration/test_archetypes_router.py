"""Integration tests for archetypes router."""

from unittest.mock import MagicMock

import pytest


@pytest.mark.integration
def test_list_archetypes_returns_200(test_client, mock_bq: MagicMock) -> None:
    mock_bq.query.return_value.result.return_value = iter([])
    r = test_client.get("/api/v1/archetypes")
    assert r.status_code == 200
    assert "archetypes" in r.json()


@pytest.mark.integration
def test_get_archetype_coaches_returns_200(test_client, mock_bq: MagicMock) -> None:
    def side_effect(q, job_config=None):
        r = MagicMock()
        if "COUNT" in q:
            r.result.return_value = iter([MagicMock(n=0)])
        else:
            r.result.return_value = iter([])
        return r
    mock_bq.query.side_effect = side_effect
    r = test_client.get("/api/v1/archetypes/Structure%20%26%20Discipline/coaches")
    assert r.status_code == 200
    data = r.json()
    assert "coaches" in data
    assert "total" in data
