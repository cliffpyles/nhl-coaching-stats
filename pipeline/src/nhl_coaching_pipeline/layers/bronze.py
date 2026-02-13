"""Bronze layer: raw ingestion from NHL API to GCS NDJSON."""

import hashlib
import json
import logging
from datetime import datetime, timezone
from typing import Any

import httpx

from nhl_coaching_pipeline.clients.gcp import bronze_path, write_ndjson_to_gcs
from nhl_coaching_pipeline.clients.nhl_api import NHLStatsClient
from nhl_coaching_pipeline.config import STAT_REPORT_TYPES, Settings

logger = logging.getLogger(__name__)


def _payload_hash(obj: Any) -> str:
    s = json.dumps(obj, separators=(",", ":"), ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _extract_rows(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Normalize API response to list of rows (for NDJSON)."""
    if isinstance(data, list):
        return data
    for key in ("data", "rows", "results"):
        if key in data and isinstance(data[key], list):
            return data[key]
    return [data]


async def run_bronze(
    bucket_name: str,
    settings: Settings | None = None,
    run_ts: datetime | None = None,
) -> dict[str, Any]:
    """
    Fetch leadership + all coach stat reports from NHL API;
    write raw JSON to GCS as NDJSON partitioned by run_date and entity_type.
    Returns metrics (counts of entities written).
    """
    settings = settings or Settings()
    run_ts = run_ts or datetime.now(timezone.utc)
    run_date = run_ts.strftime("%Y-%m-%d")
    client_nhl = NHLStatsClient(settings)
    gcs = None  # lazy init when we have project
    if not bucket_name:
        bucket_name = settings.gcs_bronze_bucket
    if not bucket_name:
        raise ValueError("gcs_bronze_bucket must be set")

    from google.cloud import storage

    gcs = storage.Client(project=settings.gcp_project_id or None)

    metrics: dict[str, Any] = {
        "leadership_rows": 0,
        "report_files": 0,
        "run_date": run_date,
    }

    async with httpx.AsyncClient() as http_client:
        # 1. Leadership
        try:
            leadership_data = await client_nhl.get_leadership(http_client)
            rows = _extract_rows(leadership_data)
            path = bronze_path(run_date, "leadership")
            write_ndjson_to_gcs(bucket_name, path, rows, gcs)
            metrics["leadership_rows"] = len(rows)
            logger.info("Bronze: wrote leadership %s rows to %s", len(rows), path)
        except Exception as e:
            logger.exception("Bronze: failed to fetch/write leadership")
            raise

        # 2. Stat reports (one NDJSON file per report type)
        for report_type in STAT_REPORT_TYPES:
            try:
                report_data = await client_nhl.get_report(http_client, report_type)
                rows = _extract_rows(report_data)
                path = bronze_path(run_date, report_type)
                write_ndjson_to_gcs(bucket_name, path, rows, gcs)
                metrics["report_files"] = metrics.get("report_files", 0) + 1
                logger.info("Bronze: wrote %s %s rows to %s", report_type, len(rows), path)
            except Exception as e:
                logger.warning("Bronze: failed report %s: %s", report_type, e)
                raise

    return metrics
