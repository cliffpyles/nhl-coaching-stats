# Enable required GCP APIs for serverless stack
resource "google_project_service" "run" {
  project = var.project_id
  service = "run.googleapis.com"
}

resource "google_project_service" "bq" {
  project = var.project_id
  service = "bigquery.googleapis.com"
}

resource "google_project_service" "gcs" {
  project = var.project_id
  service = "storage.googleapis.com"
}

resource "google_project_service" "scheduler" {
  project = var.project_id
  service = "cloudscheduler.googleapis.com"
}

resource "google_project_service" "artifact_registry" {
  project = var.project_id
  service = "artifactregistry.googleapis.com"
}
