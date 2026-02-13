"""Async NHL Stats API client with adaptive throttling and retries."""

import asyncio
import logging
import math
import time
from typing import Any, Optional

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from nhl_coaching_pipeline.config import STAT_REPORT_TYPES, Settings

logger = logging.getLogger(__name__)


class RetryableHTTPError(Exception):
    """Raised on 429 or 5xx to trigger retry."""

    def __init__(self, status_code: int, url: str) -> None:
        super().__init__(f"RetryableHTTPError status={status_code} url={url}")
        self.status_code = status_code
        self.url = url


class AdaptiveLimiter:
    """Tracks 429/5xx and adaptively shrinks/grows concurrency."""

    def __init__(
        self,
        max_concurrency: int,
        min_concurrency: int,
        penalty_429: float,
        penalty_5xx: float,
        recover_after_s: float,
    ) -> None:
        self._max = max_concurrency
        self._min = min_concurrency
        self._current = max_concurrency
        self._last_penalty_ts = 0.0
        self._lock = asyncio.Lock()
        self._penalty_429 = penalty_429
        self._penalty_5xx = penalty_5xx
        self._recover_after_s = recover_after_s

    @property
    def current(self) -> int:
        return self._current

    async def record_status(self, status_code: int) -> None:
        async with self._lock:
            now = time.time()
            if status_code == 429:
                self._current = max(
                    self._min,
                    int(math.ceil(self._current * self._penalty_429)),
                )
                self._last_penalty_ts = now
            elif 500 <= status_code <= 599:
                self._current = max(
                    self._min,
                    int(math.ceil(self._current * self._penalty_5xx)),
                )
                self._last_penalty_ts = now
            else:
                if (
                    self._current < self._max
                    and (now - self._last_penalty_ts) > self._recover_after_s
                ):
                    self._current = min(self._current + 1, self._max)


class NHLStatsClient:
    """Async client for NHL Stats REST API (coach/leader data)."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings or Settings()
        self._base = self._settings.nhl_api_base_url.rstrip("/")
        self._limiter = AdaptiveLimiter(
            max_concurrency=self._settings.nhl_api_max_concurrency,
            min_concurrency=self._settings.nhl_api_min_concurrency,
            penalty_429=self._settings.rate_limit_penalty_429,
            penalty_5xx=self._settings.rate_limit_penalty_5xx,
            recover_after_s=self._settings.rate_limit_recover_after_s,
        )

    def _url_leadership(self) -> str:
        # Franchise leadership / head coaches list
        return f"{self._base}/stats/rest/en/leadership"

    def _url_report(self, report_type: str) -> str:
        # Coach leaderboard by report type (e.g. summary, powerplay)
        return f"{self._base}/stats/rest/en/leaderboard/coaches/{report_type}"

    @retry(
        wait=wait_exponential_jitter(
            initial=0.25,
            max=8.0,
        ),
        stop=stop_after_attempt(7),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.TransportError, RetryableHTTPError)),
        reraise=True,
    )
    async def _get_json(
        self,
        client: httpx.AsyncClient,
        url: str,
        params: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        r = await client.get(
            url,
            params=params,
            timeout=self._settings.nhl_api_timeout,
            headers={"User-Agent": "nhl-coaching-pipeline/1.0"},
        )
        await self._limiter.record_status(r.status_code)
        if r.status_code == 429:
            raise RetryableHTTPError(429, url)
        if 500 <= r.status_code <= 599:
            raise RetryableHTTPError(r.status_code, url)
        if 400 <= r.status_code <= 499:
            r.raise_for_status()
        return r.json()

    async def get_leadership(self, client: httpx.AsyncClient) -> dict[str, Any]:
        """Fetch leadership/coach assignment data."""
        url = self._url_leadership()
        return await self._get_json(client, url)

    async def get_report(
        self,
        client: httpx.AsyncClient,
        report_type: str,
        params: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """Fetch a single coach stat report (e.g. summary, powerplay)."""
        url = self._url_report(report_type)
        return await self._get_json(client, url, params=params)

    async def get_all_reports(
        self,
        client: httpx.AsyncClient,
        report_types: Optional[list[str]] = None,
    ) -> dict[str, dict[str, Any]]:
        """Fetch all stat report types; returns {report_type: response}."""
        report_types = report_types or STAT_REPORT_TYPES
        sem = asyncio.Semaphore(self._limiter.current)

        async def fetch_one(rt: str) -> tuple[str, dict[str, Any]]:
            async with sem:
                data = await self.get_report(client, rt)
                return (rt, data)

        results = await asyncio.gather(
            *[fetch_one(rt) for rt in report_types],
            return_exceptions=True,
        )
        out: dict[str, dict[str, Any]] = {}
        for r in results:
            if isinstance(r, Exception):
                logger.warning("Failed to fetch report: %s", r)
                raise r
            rt, data = r
            out[rt] = data
        return out
