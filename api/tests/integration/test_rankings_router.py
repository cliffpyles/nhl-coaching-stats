"""Integration tests for rankings router."""

from unittest.mock import MagicMock

import pytest


@pytest.mark.integration
def test_rankings_invalid_category_returns_404(test_client) -> None:
    r = test_client.get("/api/v1/rankings/invalid_category")
    assert r.status_code == 404


@pytest.mark.integration
def test_rankings_overall_returns_200(test_client, mock_bq: MagicMock) -> None:
    def side_effect(q, job_config=None):
        r = MagicMock()
        if "COUNT" in q:
            r.result.return_value = iter([MagicMock(n=0)])
        else:
            r.result.return_value = iter([])
        return r
    mock_bq.query.side_effect = side_effect
    r = test_client.get("/api/v1/rankings/overall")
    assert r.status_code == 200
    data = r.json()
    assert data["category"] == "overall"
    assert "rankings" in data
    assert "total" in data
