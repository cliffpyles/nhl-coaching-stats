# Pipeline module: Cloud Run Job with IAM (GCS write, BQ write)

variable "project_id" {}
variable "region" {}
variable "image" {}
variable "environment" {}
variable "bronze_bucket_name" {}
variable "bq_silver_dataset" {}
variable "bq_gold_dataset" {}

output "job_name" {
  value       = google_cloud_run_v2_job.pipeline.name
  description = "Full resource name for scheduler"
}
output "job_full_name" {
  value = google_cloud_run_v2_job.pipeline.name
}

resource "google_service_account" "pipeline" {
  account_id   = "nhl-pipeline"
  display_name = "NHL Coaching Pipeline"
  project      = var.project_id
}

# GCS write on bronze bucket
resource "google_storage_bucket_iam_member" "pipeline_bronze" {
  bucket = var.bronze_bucket_name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${google_service_account.pipeline.email}"
}

# BQ write on silver and gold
resource "google_bigquery_dataset_iam_member" "pipeline_silver" {
  project    = var.project_id
  dataset_id = var.bq_silver_dataset
  role       = "roles/bigquery.dataEditor"
  member     = "serviceAccount:${google_service_account.pipeline.email}"
}
resource "google_bigquery_dataset_iam_member" "pipeline_gold" {
  project    = var.project_id
  dataset_id = var.bq_gold_dataset
  role       = "roles/bigquery.dataEditor"
  member     = "serviceAccount:${google_service_account.pipeline.email}"
}

resource "google_cloud_run_v2_job" "pipeline" {
  name     = "nhl-coaching-pipeline"
  location = var.region
  project  = var.project_id

  template {
    template {
      service_account = google_service_account.pipeline.email
      containers {
        image = var.image
        resources {
          limits = { cpu = "2", memory = "2Gi" }
        }
      }
    }
  }

}
