"""GCP client wrappers for GCS and BigQuery."""

import json
import logging
from datetime import datetime, timezone
from typing import Any, Iterator

from google.cloud import bigquery, storage

from nhl_coaching_pipeline.config import Settings

logger = logging.getLogger(__name__)


def _default_settings() -> Settings:
    return Settings()


def gcs_client(settings: Settings | None = None) -> storage.Client:
    settings = settings or _default_settings()
    return storage.Client(project=settings.gcp_project_id)


def bq_client(settings: Settings | None = None) -> bigquery.Client:
    settings = settings or _default_settings()
    return bigquery.Client(project=settings.gcp_project_id, location=settings.bq_location)


def write_ndjson_to_gcs(
    bucket_name: str,
    blob_path: str,
    records: list[dict[str, Any]],
    client: storage.Client | None = None,
) -> str:
    """
    Write a list of JSON-serializable dicts as NDJSON to GCS.
    Returns the URI (gs://bucket/path).
    """
    client = client or storage.Client()
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(blob_path)
    lines = [json.dumps(r, separators=(",", ":"), ensure_ascii=False) for r in records]
    blob.upload_from_string("\n".join(lines), content_type="application/x-ndjson")
    return f"gs://{bucket_name}/{blob_path}"


def bronze_path(run_date: str, entity_type: str, suffix: str = "ndjson") -> str:
    """Partitioned path for Bronze: run_date=YYYY-MM-DD/entity_type=.../file."""
    return f"run_date={run_date}/entity_type={entity_type}/data.{suffix}"


def list_bronze_blobs(
    bucket_name: str,
    run_date: str,
    client: storage.Client | None = None,
) -> list[storage.Blob]:
    """List blobs under run_date= for a given run."""
    client = client or storage.Client()
    bucket = client.bucket(bucket_name)
    prefix = f"run_date={run_date}/"
    return list(bucket.list_blobs(prefix=prefix))


def read_ndjson_from_gcs(
    bucket_name: str,
    blob_path: str,
    client: storage.Client | None = None,
) -> list[dict[str, Any]]:
    """Read NDJSON from GCS into list of dicts."""
    client = client or storage.Client()
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(blob_path)
    content = blob.download_as_text()
    return [json.loads(line) for line in content.strip().split("\n") if line]
