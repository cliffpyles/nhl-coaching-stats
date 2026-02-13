# API module: Cloud Run Service with IAM (BQ read-only)

variable "project_id" {}
variable "region" {}
variable "image" {}
variable "environment" {}
variable "bq_gold_dataset" {
  type    = string
  default = "nhl_gold"
}
variable "bq_silver_dataset" {
  type    = string
  default = "nhl_silver"
}

output "service_url" {
  value = google_cloud_run_v2_service.api.uri
}

resource "google_service_account" "api" {
  account_id   = "nhl-api"
  display_name = "NHL Coaching API"
  project      = var.project_id
}

# BQ read-only on gold (and silver if needed)
resource "google_bigquery_dataset_iam_member" "api_gold" {
  project    = var.project_id
  dataset_id = var.bq_gold_dataset
  role       = "roles/bigquery.dataViewer"
  member     = "serviceAccount:${google_service_account.api.email}"
}
resource "google_bigquery_dataset_iam_member" "api_silver" {
  project    = var.project_id
  dataset_id = var.bq_silver_dataset
  role       = "roles/bigquery.dataViewer"
  member     = "serviceAccount:${google_service_account.api.email}"
}

resource "google_cloud_run_v2_service" "api" {
  name     = "nhl-coaching-api"
  location = var.region
  project  = var.project_id

  template {
    service_account = google_service_account.api.email
    containers {
      image = var.image
      resources {
        limits = { cpu = "1", memory = "512Mi" }
      }
    }
    scaling {
      min_instance_count = 0
      max_instance_count = 10
    }
  }

}

# Allow unauthenticated invokes (optional; use IAP in prod)
resource "google_cloud_run_v2_service_iam_member" "api_public" {
  project  = var.project_id
  location = var.region
  name     = google_cloud_run_v2_service.api.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}
