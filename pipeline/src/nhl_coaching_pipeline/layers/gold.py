"""Gold layer: compute rankings, archetypes (K-Means), PCA similarity; write to BigQuery."""

import logging
from typing import Any

import numpy as np
import pandas as pd
from google.cloud import bigquery
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.preprocessing import RobustScaler

from nhl_coaching_pipeline.config import Settings

logger = logging.getLogger(__name__)

# Feature set for archetype clustering (rate stats only)
ARCHETYPE_FEATURES = [
    "summary.goals_for_per_game",
    "summary.goals_against_per_game",
    "summary.power_play_pct",
    "percentages.sat_pct",
    "penalties.net_penalties_per60",
    "savePercentage.save_pct",
]

ARCHETYPE_NAMES = {
    "0": "Goaltending Dependent",
    "1": "Structure & Discipline",
    "2": "Neutralizers",
    "3": "Firewagon Hockey",
}

MIN_GAMES_COL = "summary.games_played"
POINT_PCT_COL = "summary.point_pct"
GF_GP_COL = "summary.goals_for_per_game"
GA_GP_COL = "summary.goals_against_per_game"
PP_PCT_COL = "summary.power_play_pct"
PK_PCT_COL = "summary.penalty_kill_pct"


def run_gold(
    project_id: str,
    silver_dataset: str,
    gold_dataset: str,
    min_games: int = 50,
    n_clusters: int = 4,
    settings: Settings | None = None,
    bq_client: bigquery.Client | None = None,
) -> dict[str, Any]:
    """
    Read silver coach_tenure_silver, compute rankings + archetypes + PCA, write gold tables.
    """
    settings = settings or Settings()
    project_id = project_id or settings.gcp_project_id
    silver_dataset = silver_dataset or settings.bq_silver_dataset
    gold_dataset = gold_dataset or settings.bq_gold_dataset
    min_games = min_games or settings.pipeline_min_games_threshold
    n_clusters = n_clusters or settings.pipeline_archetype_clusters

    if not project_id:
        raise ValueError("gcp_project_id required")

    bq = bq_client or bigquery.Client(
        project=project_id,
        location=settings.bq_location,
    )

    silver_table = f"{project_id}.{silver_dataset}.coach_tenure_silver"
    query = f"SELECT * FROM `{silver_table}`"
    df = bq.query(query).to_dataframe()
    if df.empty:
        logger.warning("Gold: no silver data")
        return {"rows": 0}

    # Filter by min games
    if MIN_GAMES_COL in df.columns:
        df = df[df[MIN_GAMES_COL] >= min_games].copy()
    if df.empty:
        logger.warning("Gold: no rows after min_games filter")
        return {"rows": 0}

    # Rankings: add special_teams_index, rank by category
    if PP_PCT_COL in df.columns and PK_PCT_COL in df.columns:
        df["special_teams_index"] = df[PP_PCT_COL].fillna(0) + df[PK_PCT_COL].fillna(0)
    else:
        df["special_teams_index"] = 0.0

    for col, rank_col in [
        (POINT_PCT_COL, "rank_overall"),
        (GF_GP_COL, "rank_offense"),
        (GA_GP_COL, "rank_defense"),
        ("special_teams_index", "rank_special_teams"),
    ]:
        if col in df.columns:
            df[rank_col] = df[col].rank(ascending=(col == GA_GP_COL), method="min").astype(int)
        else:
            df[rank_col] = np.nan

    # Archetypes + PCA: need rate stats
    features = [f for f in ARCHETYPE_FEATURES if f in df.columns]
    df["pc1"] = np.nan
    df["pc2"] = np.nan
    df["archetype"] = ""
    df["cluster"] = ""
    df["match_strength"] = 0.0

    if len(features) >= 2:
        X = df[features].fillna(df[features].median())
        scaler = RobustScaler()
        X_scaled = scaler.fit_transform(X)

        # K-Means archetypes
        n_clusters_actual = min(n_clusters, len(df))
        kmeans = KMeans(n_clusters=n_clusters_actual, random_state=42, n_init=10)
        df["cluster"] = kmeans.fit_predict(X_scaled).astype(str)
        df["archetype"] = df["cluster"].map(ARCHETYPE_NAMES)

        # Fit score: distance to centroid -> match strength 0-100
        centers = kmeans.cluster_centers_
        dists = np.array(
            [
                np.linalg.norm(X_scaled[i] - centers[int(df["cluster"].iloc[i])])
                for i in range(len(df))
            ]
        )
        max_d = dists.max() or 1.0
        df["match_strength"] = (100 - (dists / max_d * 100)).clip(0, 100)

        # PCA for similarity
        pca = PCA(n_components=2)
        comp = pca.fit_transform(X_scaled)
        df["pc1"] = comp[:, 0]
        df["pc2"] = comp[:, 1]
    else:
        logger.warning("Gold: insufficient features for clustering/PCA")

    # Write gold table
    gold_table = f"{project_id}.{gold_dataset}.coach_analytics_gold"
    job_config = bigquery.LoadJobConfig(
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        autodetect=True,
    )
    job = bq.load_table_from_dataframe(df, gold_table, job_config=job_config)
    job.result()
    logger.info("Gold: loaded %s rows to %s", len(df), gold_table)

    return {"rows": len(df), "archetypes": list(ARCHETYPE_NAMES.values())}
