"""Shared pytest fixtures for API tests."""

from contextlib import asynccontextmanager
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient

from nhl_coaching_api.config import Settings
from nhl_coaching_api.routers import coaches, rankings, archetypes


def _create_test_app(mock_bq: MagicMock, settings: Settings) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.bq = mock_bq
        app.state.settings = settings
        yield

    test_app = FastAPI(title="Test", lifespan=lifespan)
    test_app.add_middleware(
        CORSMiddleware,
        allow_origins="*",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    test_app.include_router(coaches.router, prefix="/api/v1", tags=["coaches"])
    test_app.include_router(rankings.router, prefix="/api/v1", tags=["rankings"])
    test_app.include_router(archetypes.router, prefix="/api/v1", tags=["archetypes"])

    @test_app.get("/api/v1/health")
    def health():
        return {"status": "ok"}

    return test_app


@pytest.fixture
def settings() -> Settings:
    return Settings(
        gcp_project_id="test-project",
        bq_gold_dataset="nhl_gold",
        bq_silver_dataset="nhl_silver",
    )


@pytest.fixture
def mock_bq() -> MagicMock:
    return MagicMock()


@pytest.fixture
def sample_coach_data() -> list[dict]:
    return [
        {
            "leader_name": "Coach One",
            "leader_team_id": 1,
            "tenure_start": "2020-01-01",
            "tenure_end": "2023-06-30",
            "rank_overall": 1,
            "archetype": "Structure & Discipline",
        },
    ]


@pytest.fixture
def sample_rankings_data() -> list[dict]:
    return [
        {"leader_name": "Coach A", "rank_overall": 1},
        {"leader_name": "Coach B", "rank_overall": 2},
    ]


@pytest.fixture
def test_client(mock_bq: MagicMock, settings: Settings) -> TestClient:
    """TestClient using a test app with mock BQ and settings in lifespan."""
    test_app = _create_test_app(mock_bq, settings)
    with TestClient(test_app) as client:
        yield client
