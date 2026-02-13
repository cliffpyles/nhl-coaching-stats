"""Unit tests for NHL API client (respx mocks for throttling/retries/429s)."""

import pytest
import respx
from httpx import Response

from nhl_coaching_pipeline.clients.nhl_api import (
    NHLStatsClient,
    RetryableHTTPError,
    AdaptiveLimiter,
)
from nhl_coaching_pipeline.config import Settings


@pytest.mark.unit
@pytest.mark.asyncio
@respx.mock
async def test_get_leadership_returns_json(settings: Settings) -> None:
    respx.get("https://api.nhle.com/stats/rest/en/leadership").mock(
        return_value=Response(200, json={"data": [{"leaderName": "Test"}]})
    )
    client = NHLStatsClient(settings)
    import httpx
    async with httpx.AsyncClient() as http:
        data = await client.get_leadership(http)
    assert "data" in data
    assert data["data"][0]["leaderName"] == "Test"


@pytest.mark.unit
@pytest.mark.asyncio
@respx.mock
async def test_get_report_returns_json(settings: Settings) -> None:
    respx.get("https://api.nhle.com/stats/rest/en/leaderboard/coaches/summary").mock(
        return_value=Response(200, json={"data": [{"gamesPlayed": 82}]})
    )
    client = NHLStatsClient(settings)
    import httpx
    async with httpx.AsyncClient() as http:
        data = await client.get_report(http, "summary")
    assert data["data"][0]["gamesPlayed"] == 82


@pytest.mark.unit
@pytest.mark.asyncio
@respx.mock
async def test_429_raises_retryable_error(settings: Settings) -> None:
    respx.get("https://api.nhle.com/stats/rest/en/leadership").mock(
        return_value=Response(429)
    )
    client = NHLStatsClient(settings)
    import httpx
    async with httpx.AsyncClient() as http:
        with pytest.raises(RetryableHTTPError) as exc_info:
            await client.get_leadership(http)
    assert exc_info.value.status_code == 429


@pytest.mark.unit
@pytest.mark.asyncio
@respx.mock
async def test_5xx_raises_retryable_error(settings: Settings) -> None:
    respx.get("https://api.nhle.com/stats/rest/en/leadership").mock(
        return_value=Response(503)
    )
    client = NHLStatsClient(settings)
    import httpx
    async with httpx.AsyncClient() as http:
        with pytest.raises(RetryableHTTPError) as exc_info:
            await client.get_leadership(http)
    assert exc_info.value.status_code == 503


@pytest.mark.unit
@pytest.mark.asyncio
async def test_adaptive_limiter_shrinks_on_429() -> None:
    limiter = AdaptiveLimiter(10, 2, 0.65, 0.85, 30.0)
    await limiter.record_status(429)
    assert limiter.current < 10
    assert limiter.current >= 2
