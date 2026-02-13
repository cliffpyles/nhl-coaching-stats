# Scheduler: Cloud Scheduler job to trigger pipeline; IAM for run.invoker

variable "project_id" {}
variable "region" {}
variable "pipeline_job" {}
variable "cron_expression" {}

locals {
  run_job_uri = "https://run.googleapis.com/v2/${var.pipeline_job}:run"
}

resource "google_service_account" "scheduler" {
  account_id   = "nhl-scheduler"
  display_name = "NHL Coaching Pipeline Scheduler"
  project      = var.project_id
}

# Scheduler SA must be able to invoke the Cloud Run Job (use job short name)
locals {
  job_short_name = try(split("/", var.pipeline_job)[length(split("/", var.pipeline_job)) - 1], "nhl-coaching-pipeline")
}

resource "google_cloud_run_v2_job_iam_member" "scheduler_invoker" {
  project  = var.project_id
  location = var.region
  name     = local.job_short_name
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.scheduler.email}"
}

resource "google_cloud_scheduler_job" "pipeline" {
  name             = "nhl-coaching-pipeline-daily"
  schedule         = var.cron_expression
  time_zone        = "UTC"
  attempt_deadline = "3600s"
  region           = var.region
  project          = var.project_id

  http_target {
    uri         = local.run_job_uri
    http_method = "POST"
    oauth_token {
      service_account_email = google_service_account.scheduler.email
    }
  }

}
