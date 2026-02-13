"""Integration tests for coaches router."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_health_returns_ok(test_client: TestClient) -> None:
    r = test_client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


@pytest.mark.integration
def test_list_coaches_returns_200(test_client: TestClient, mock_bq: MagicMock) -> None:
    def side_effect(q, job_config=None):
        r = MagicMock()
        if "COUNT" in q:
            r.result.return_value = iter([MagicMock(n=0)])
        else:
            r.result.return_value = iter([])
        return r
    mock_bq.query.side_effect = side_effect
    r = test_client.get("/api/v1/coaches")
    assert r.status_code == 200
    data = r.json()
    assert "coaches" in data
    assert "total" in data


@pytest.mark.integration
def test_get_coach_404_when_not_found(test_client: TestClient, mock_bq: MagicMock) -> None:
    mock_bq.query.return_value.result.return_value = iter([])
    r = test_client.get("/api/v1/coaches/Unknown|99|2000-01-01|2001-01-01")
    assert r.status_code == 404


@pytest.mark.integration
def test_compare_coaches_400_when_ids_empty(test_client: TestClient) -> None:
    r = test_client.get("/api/v1/coaches/compare?ids=")
    assert r.status_code == 422 or r.status_code == 400
