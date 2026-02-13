"""Silver layer: read from GCS, normalize, merge coach stat reports, write to BigQuery."""

import json
import logging
import re
from typing import Any

import pandas as pd
from google.cloud import bigquery, storage
from functools import reduce

from nhl_coaching_pipeline.clients.gcp import list_bronze_blobs, read_ndjson_from_gcs
from nhl_coaching_pipeline.config import Settings

logger = logging.getLogger(__name__)

MERGE_KEYS = ["leader_name", "leader_team_id", "tenure_start", "tenure_end"]

# Canonical key mapping from API camelCase to merge key names
KEY_ALIASES = {
    "leader_name": ["leaderName", "leader_name", "name"],
    "leader_team_id": ["leaderTeamId", "leader_team_id", "teamId", "team_id"],
    "tenure_start": ["tenureStart", "tenure_start", "start_date_clean", "startDate"],
    "tenure_end": ["tenureEnd", "tenure_end", "end_date_clean", "endDate"],
}


def to_snake_case(name: str) -> str:
    """Convert camelCase/PascalCase to snake_case."""
    s1 = re.sub("(.)([A-Z][a-z]+)", r"\1_\2", str(name))
    return re.sub("([a-z0-9])([A-Z])", r"\1_\2", s1).lower()


def normalize_columns(df: pd.DataFrame, merge_keys: list[str]) -> pd.DataFrame:
    """Rename columns to snake_case; keep merge key names as-is if present."""
    rename: dict[str, str] = {}
    for col in df.columns:
        snake = to_snake_case(col)
        if col in merge_keys or snake in merge_keys:
            rename[col] = snake if snake in merge_keys else col
        else:
            rename[col] = snake
    return df.rename(columns=rename)


def align_merge_keys(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure merge key columns exist under canonical names."""
    for canonical, aliases in KEY_ALIASES.items():
        if canonical in df.columns:
            continue
        for a in aliases:
            if a in df.columns:
                df = df.rename(columns={a: canonical})
                break
    return df


def rename_report_columns(
    dfs_dict: dict[str, pd.DataFrame],
    merge_keys: list[str],
) -> dict[str, pd.DataFrame]:
    """Prefix non-merge columns with report name: {report}.{snake_col}."""
    out: dict[str, pd.DataFrame] = {}
    for report_name, df in dfs_dict.items():
        new_cols = []
        for col in df.columns:
            if col in merge_keys:
                new_cols.append(col)
            else:
                new_cols.append(f"{report_name}.{col}")
        df_clean = df.copy()
        df_clean.columns = new_cols
        out[report_name] = df_clean
    return out


def run_dq(df: pd.DataFrame, merge_keys: list[str]) -> tuple[pd.DataFrame, dict[str, Any]]:
    """
    Data quality: drop duplicate keys, basic null/range checks.
    Returns (cleaned_df, details_dict).
    """
    details: dict[str, Any] = {"duplicates_removed": 0, "null_counts": {}}
    before = len(df)
    df = df.drop_duplicates(subset=merge_keys, keep="first")
    details["duplicates_removed"] = before - len(df)
    for k in merge_keys:
        if k in df.columns:
            details["null_counts"][k] = int(df[k].isna().sum())
    return df, details


def run_silver(
    bucket_name: str,
    run_date: str,
    project_id: str,
    dataset_id: str,
    settings: Settings | None = None,
    gcs_client: storage.Client | None = None,
    bq_client: bigquery.Client | None = None,
) -> dict[str, Any]:
    """
    Read Bronze NDJSON from GCS for run_date, normalize, merge, DQ, load to BigQuery.
    """
    settings = settings or Settings()
    bucket_name = bucket_name or settings.gcs_bronze_bucket
    project_id = project_id or settings.gcp_project_id
    dataset_id = dataset_id or settings.bq_silver_dataset
    if not bucket_name or not project_id:
        raise ValueError("gcs_bronze_bucket and gcp_project_id required")

    gcs = gcs_client or storage.Client(project=project_id)
    bq = bq_client or bigquery.Client(project=project_id, location=settings.bq_location)

    prefix = f"run_date={run_date}/"
    bucket = gcs.bucket(bucket_name)
    blobs = list(bucket.list_blobs(prefix=prefix))

    # Group blobs by entity_type (path: run_date=.../entity_type=XXX/data.ndjson)
    entity_blobs: dict[str, storage.Blob] = {}
    for b in blobs:
        if b.name.endswith(".ndjson") or b.name.endswith(".json"):
            parts = b.name.split("/")
            for i, p in enumerate(parts):
                if p.startswith("entity_type="):
                    entity_type = p.replace("entity_type=", "")
                    entity_blobs[entity_type] = b
                    break

    dfs_dict: dict[str, pd.DataFrame] = {}
    for entity_type, blob in entity_blobs.items():
        content = blob.download_as_text()
        lines = [line for line in content.strip().split("\n") if line]
        if not lines:
            continue
        rows = [json.loads(line) for line in lines]
        df = pd.DataFrame(rows)
        if df.empty:
            continue
        df = normalize_columns(df, MERGE_KEYS)
        df = align_merge_keys(df)
        # Keep only rows that have at least one merge key (coach tenure records)
        key_cols = [c for c in MERGE_KEYS if c in df.columns]
        if not key_cols:
            logger.warning("Silver: no merge keys in entity_type=%s, skipping", entity_type)
            continue
        df, dq = run_dq(df, key_cols)
        logger.info("Silver: %s rows for %s (dq: %s)", len(df), entity_type, dq)
        dfs_dict[entity_type] = df

    if not dfs_dict:
        logger.warning("Silver: no data for run_date=%s", run_date)
        return {"rows": 0, "run_date": run_date}

    # Prefix non-merge columns with report name to avoid collisions
    cleaned = rename_report_columns(dfs_dict, MERGE_KEYS)
    merge_keys_present = [k for k in MERGE_KEYS if k in next(iter(cleaned.values())).columns]
    if not merge_keys_present:
        logger.warning("Silver: no merge keys found in any report")
        return {"rows": 0, "run_date": run_date}

    merged = reduce(
        lambda left, right: pd.merge(left, right, on=merge_keys_present, how="outer"),
        list(cleaned.values()),
    )
    merged, dq_final = run_dq(merged, merge_keys_present)
    cols_order = merge_keys_present + [c for c in merged.columns if c not in merge_keys_present]
    merged = merged[[c for c in cols_order if c in merged.columns]]

    table_id = f"{project_id}.{dataset_id}.coach_tenure_silver"
    job_config = bigquery.LoadJobConfig(
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        autodetect=True,
    )
    job = bq.load_table_from_dataframe(merged, table_id, job_config=job_config)
    job.result()
    logger.info("Silver: loaded %s rows to %s", len(merged), table_id)

    return {
        "rows": len(merged),
        "run_date": run_date,
        "dq": dq_final,
    }
