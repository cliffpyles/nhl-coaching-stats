"""Pipeline entrypoint: run Bronze -> Silver -> Gold sequentially."""

import asyncio
import logging
import sys
from datetime import datetime, timezone

from nhl_coaching_pipeline.config import Settings
from nhl_coaching_pipeline.layers.bronze import run_bronze
from nhl_coaching_pipeline.layers.silver import run_silver
from nhl_coaching_pipeline.layers.gold import run_gold

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("nhl_coaching_pipeline")


def main() -> int:
    settings = Settings()
    run_ts = datetime.now(timezone.utc)
    run_date = run_ts.strftime("%Y-%m-%d")
    bucket = settings.gcs_bronze_bucket
    project = settings.gcp_project_id

    if not bucket or not project:
        logger.error("Set GCS_BRONZE_BUCKET and GCP_PROJECT_ID (e.g. in .env)")
        return 1

    metrics: dict = {
        "run_date": run_date,
        "started_at": run_ts.isoformat(),
        "bronze": None,
        "silver": None,
        "gold": None,
        "status": "ok",
    }

    try:
        # Bronze: fetch from NHL API -> GCS
        logger.info("Running Bronze layer")
        bronze_metrics = asyncio.run(
            run_bronze(bucket_name=bucket, settings=settings, run_ts=run_ts)
        )
        metrics["bronze"] = bronze_metrics
        logger.info("Bronze complete: %s", bronze_metrics)

        # Silver: GCS -> BigQuery
        logger.info("Running Silver layer")
        silver_metrics = run_silver(
            bucket_name=bucket,
            run_date=run_date,
            project_id=project,
            dataset_id=settings.bq_silver_dataset,
            settings=settings,
        )
        metrics["silver"] = silver_metrics
        logger.info("Silver complete: %s", silver_metrics)

        # Gold: BigQuery silver -> analytics -> BigQuery gold
        logger.info("Running Gold layer")
        gold_metrics = run_gold(
            project_id=project,
            silver_dataset=settings.bq_silver_dataset,
            gold_dataset=settings.bq_gold_dataset,
            min_games=settings.pipeline_min_games_threshold,
            n_clusters=settings.pipeline_archetype_clusters,
            settings=settings,
        )
        metrics["gold"] = gold_metrics
        logger.info("Gold complete: %s", gold_metrics)

    except Exception as e:
        logger.exception("Pipeline failed: %s", e)
        metrics["status"] = "error"
        metrics["error"] = str(e)
        return 1

    logger.info("Pipeline finished successfully. Metrics: %s", metrics)
    return 0


if __name__ == "__main__":
    sys.exit(main())
