"""Analytics service: rankings, archetypes, compare, similar coaches."""

from typing import Any

from google.cloud import bigquery

from nhl_coaching_api.config import Settings


def _gold_table(settings: Settings) -> str:
    return f"`{settings.gcp_project_id}.{settings.bq_gold_dataset}.coach_analytics_gold`"


def _row_to_dict(row: bigquery.Row) -> dict[str, Any]:
    return dict(row.items())


_CATEGORY_ORDER: dict[str, str] = {
    "overall": "rank_overall",
    "offense": "rank_offense",
    "defense": "rank_defense",
    "special_teams": "rank_special_teams",
    "discipline": "rank_overall",
    "clutch": "rank_overall",
}


def get_rankings(
    bq: bigquery.Client,
    settings: Settings,
    category: str,
    min_games: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[dict[str, Any]], int]:
    """Rankings by category. Returns (rows, total)."""
    table = _gold_table(settings)
    order_col = _CATEGORY_ORDER.get(category, "rank_overall")
    where = "1=1"
    if min_games is not None:
        where += f" AND `summary.games_played` >= {int(min_games)}"
    count_sql = f"SELECT COUNT(*) AS n FROM {table} WHERE {where}"
    total = next(bq.query(count_sql).result()).n
    query = f"""
        SELECT * FROM {table}
        WHERE {where}
        ORDER BY {order_col} ASC NULLS LAST
        LIMIT {limit} OFFSET {offset}
    """
    rows = [_row_to_dict(r) for r in bq.query(query).result()]
    return rows, total


def list_archetypes(
    bq: bigquery.Client,
    settings: Settings,
) -> list[dict[str, Any]]:
    """List distinct archetypes with counts."""
    table = _gold_table(settings)
    query = f"""
        SELECT archetype AS archetype_id, archetype AS name, COUNT(*) AS coach_count
        FROM {table}
        WHERE archetype IS NOT NULL AND archetype != ''
        GROUP BY archetype
    """
    return [_row_to_dict(r) for r in bq.query(query).result()]


def get_archetype_coaches(
    bq: bigquery.Client,
    settings: Settings,
    archetype_id: str,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[dict[str, Any]], int]:
    """Coaches in an archetype. Returns (rows, total)."""
    table = _gold_table(settings)
    count_sql = f"SELECT COUNT(*) AS n FROM {table} WHERE archetype = @arch"
    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("arch", "STRING", archetype_id)]
    )
    total = next(bq.query(count_sql, job_config=job_config).result()).n
    query = f"""
        SELECT * FROM {table}
        WHERE archetype = @arch
        ORDER BY match_strength DESC NULLS LAST
        LIMIT {limit} OFFSET {offset}
    """
    job = bq.query(query, job_config=job_config)
    rows = [_row_to_dict(r) for r in job.result()]
    return rows, total


def compare_coaches(
    bq: bigquery.Client,
    settings: Settings,
    ids: list[str],
) -> dict[str, Any]:
    """Side-by-side comparison: list of coach records."""
    table = _gold_table(settings)
    # Build WHERE from composite ids (name|team_id|start|end)
    conditions = []
    params = []
    for i, coach_id in enumerate(ids[:10]):
        parts = coach_id.split("|")
        if len(parts) != 4:
            continue
        name, team_id, start, end = parts
        conditions.append(
            f"(leader_name = @n{i} AND CAST(leader_team_id AS STRING) = @t{i} "
            f"AND CAST(tenure_start AS STRING) = @s{i} AND CAST(tenure_end AS STRING) = @e{i})"
        )
        params.extend([
            bigquery.ScalarQueryParameter(f"n{i}", "STRING", name),
            bigquery.ScalarQueryParameter(f"t{i}", "STRING", team_id),
            bigquery.ScalarQueryParameter(f"s{i}", "STRING", start),
            bigquery.ScalarQueryParameter(f"e{i}", "STRING", end),
        ])
    if not conditions:
        return {"coaches": []}
    where = " OR ".join(conditions)
    query = f"SELECT * FROM {table} WHERE {where}"
    job_config = bigquery.QueryJobConfig(query_parameters=params)
    rows = [_row_to_dict(r) for r in bq.query(query, job_config=job_config).result()]
    return {"coaches": rows}


def get_similar_coaches(
    bq: bigquery.Client,
    settings: Settings,
    coach_id: str,
    limit: int = 10,
) -> dict[str, Any]:
    """Find similar coaches by Euclidean distance in PC1/PC2 space."""
    table = _gold_table(settings)
    parts = coach_id.split("|")
    if len(parts) != 4:
        return {"coach": None, "similar": []}
    name, team_id, start, end = parts
    # Get coach's pc1, pc2
    q_self = f"""
        SELECT pc1, pc2 FROM {table}
        WHERE leader_name = @name AND CAST(leader_team_id AS STRING) = @tid
          AND CAST(tenure_start AS STRING) = @start AND CAST(tenure_end AS STRING) = @end
        LIMIT 1
    """
    jc = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("name", "STRING", name),
            bigquery.ScalarQueryParameter("tid", "STRING", team_id),
            bigquery.ScalarQueryParameter("start", "STRING", start),
            bigquery.ScalarQueryParameter("end", "STRING", end),
        ]
    )
    self_rows = list(bq.query(q_self, job_config=jc).result())
    if not self_rows:
        return {"coach": None, "similar": []}
    pc1, pc2 = self_rows[0].pc1, self_rows[0].pc2
    if pc1 is None or pc2 is None:
        return {"coach": coach_id, "similar": []}
    # Distance in PC space, exclude self
    query = f"""
        SELECT *, SQRT(POW(pc1 - @p1, 2) + POW(pc2 - @p2, 2)) AS distance
        FROM {table}
        WHERE (leader_name != @name OR CAST(leader_team_id AS STRING) != @tid
               OR CAST(tenure_start AS STRING) != @start OR CAST(tenure_end AS STRING) != @end)
          AND pc1 IS NOT NULL AND pc2 IS NOT NULL
        ORDER BY distance ASC
        LIMIT {limit}
    """
    jc2 = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("p1", "FLOAT64", float(pc1)),
            bigquery.ScalarQueryParameter("p2", "FLOAT64", float(pc2)),
            bigquery.ScalarQueryParameter("name", "STRING", name),
            bigquery.ScalarQueryParameter("tid", "STRING", team_id),
            bigquery.ScalarQueryParameter("start", "STRING", start),
            bigquery.ScalarQueryParameter("end", "STRING", end),
        ]
    )
    rows = [_row_to_dict(r) for r in bq.query(query, job_config=jc2).result()]
    return {"coach": coach_id, "similar": rows}
