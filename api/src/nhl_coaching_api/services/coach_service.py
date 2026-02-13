"""Coach service: BigQuery queries for coach data from gold layer."""

from typing import Any

from google.cloud import bigquery

from nhl_coaching_api.config import Settings


def _gold_table(settings: Settings) -> str:
    return f"`{settings.gcp_project_id}.{settings.bq_gold_dataset}.coach_analytics_gold`"


def _row_to_dict(row: bigquery.Row) -> dict[str, Any]:
    return dict(row.items())


def list_coaches(
    bq: bigquery.Client,
    settings: Settings,
    team_id: int | None = None,
    min_games: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[dict[str, Any]], int]:
    """List coaches with optional filters. Returns (rows, total)."""
    table = _gold_table(settings)
    where_parts = []
    if team_id is not None:
        where_parts.append(f"leader_team_id = {int(team_id)}")
    if min_games is not None:
        where_parts.append(f"`summary.games_played` >= {int(min_games)}")
    where_sql = " AND ".join(where_parts) if where_parts else "1=1"
    count_sql = f"SELECT COUNT(*) AS n FROM {table} WHERE {where_sql}"
    count_job = bq.query(count_sql)
    total = next(count_job.result()).n
    query = f"""
        SELECT * FROM {table}
        WHERE {where_sql}
        ORDER BY rank_overall ASC NULLS LAST
        LIMIT {limit} OFFSET {offset}
    """
    job = bq.query(query)
    rows = [_row_to_dict(r) for r in job.result()]
    return rows, total


def get_coach(
    bq: bigquery.Client,
    settings: Settings,
    coach_id: str,
) -> dict[str, Any] | None:
    """Get a single coach by composite id (leader_name|leader_team_id|tenure_start|tenure_end)."""
    parts = coach_id.split("|")
    if len(parts) != 4:
        return None
    leader_name, leader_team_id, tenure_start, tenure_end = parts
    table = _gold_table(settings)
    query = f"""
        SELECT * FROM {table}
        WHERE leader_name = @name
          AND CAST(leader_team_id AS STRING) = @team_id
          AND CAST(tenure_start AS STRING) = @start
          AND CAST(tenure_end AS STRING) = @end
        LIMIT 1
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("name", "STRING", leader_name),
            bigquery.ScalarQueryParameter("team_id", "STRING", leader_team_id),
            bigquery.ScalarQueryParameter("start", "STRING", tenure_start),
            bigquery.ScalarQueryParameter("end", "STRING", tenure_end),
        ]
    )
    job = bq.query(query, job_config=job_config)
    rows = list(job.result())
    return _row_to_dict(rows[0]) if rows else None
