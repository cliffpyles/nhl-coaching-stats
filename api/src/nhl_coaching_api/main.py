"""FastAPI application entrypoint with lifespan and health."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from google.cloud import bigquery

from nhl_coaching_api.config import Settings
from nhl_coaching_api.routers import coaches, rankings, archetypes

_settings = Settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create BigQuery client and attach settings at startup."""
    app.state.settings = _settings
    app.state.bq = bigquery.Client(
        project=_settings.gcp_project_id or None,
        location=_settings.bq_location,
    )
    yield
    app.state.bq.close()


app = FastAPI(
    title="NHL Coaching Analytics API",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.api_cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(coaches.router, prefix="/api/v1", tags=["coaches"])
app.include_router(rankings.router, prefix="/api/v1", tags=["rankings"])
app.include_router(archetypes.router, prefix="/api/v1", tags=["archetypes"])


@app.get("/api/v1/health")
def health() -> dict:
    """Health check for load balancers and readiness."""
    return {"status": "ok"}
