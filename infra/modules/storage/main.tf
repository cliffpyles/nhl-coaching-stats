# Storage module: GCS Bronze bucket + BigQuery Silver/Gold datasets
# Stub - full implementation in infra-terraform

variable "project_id" {}
variable "region" {}
variable "environment" {}
variable "bronze_bucket_name" {}
variable "silver_dataset" {}
variable "gold_dataset" {}
variable "raw_retention_days" {}

output "bronze_bucket_name" {
  value = google_storage_bucket.bronze.name
}

resource "google_storage_bucket" "bronze" {
  name     = var.bronze_bucket_name
  location = var.region
  project  = var.project_id

  lifecycle_rule {
    condition {
      age = var.raw_retention_days
    }
    action {
      type          = "SetStorageClass"
      storage_class = "NEARLINE"
    }
  }
}

resource "google_bigquery_dataset" "silver" {
  dataset_id = var.silver_dataset
  project    = var.project_id
  location   = var.region
}

resource "google_bigquery_dataset" "gold" {
  dataset_id = var.gold_dataset
  project    = var.project_id
  location   = var.region
}
