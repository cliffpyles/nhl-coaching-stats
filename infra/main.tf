# Root module - composes storage, api, pipeline, scheduler
# Stub: module blocks will reference modules once they exist

module "storage" {
  source = "./modules/storage"

  project_id         = var.project_id
  region             = var.region
  environment        = var.environment
  bronze_bucket_name = var.gcs_bronze_bucket != "" ? var.gcs_bronze_bucket : "${var.project_id}-nhl-bronze"
  silver_dataset     = var.bq_silver_dataset
  gold_dataset       = var.bq_gold_dataset
  raw_retention_days = var.raw_retention_days
}

module "api" {
  source = "./modules/api"

  project_id        = var.project_id
  region            = var.region
  image             = var.api_image
  environment       = var.environment
  bq_gold_dataset   = var.bq_gold_dataset
  bq_silver_dataset = var.bq_silver_dataset
}

module "pipeline" {
  source = "./modules/pipeline"

  project_id          = var.project_id
  region              = var.region
  image               = var.pipeline_image
  environment         = var.environment
  bronze_bucket_name  = module.storage.bronze_bucket_name
  bq_silver_dataset   = var.bq_silver_dataset
  bq_gold_dataset     = var.bq_gold_dataset
}

module "scheduler" {
  source = "./modules/scheduler"

  project_id      = var.project_id
  region          = var.region
  pipeline_job    = module.pipeline.job_full_name
  cron_expression = var.scheduler_cron
}
