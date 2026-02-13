resource "google_artifact_registry_repository" "nhl" {
  project       = var.project_id
  location      = var.region
  repository_id = "nhl-coaching"
  description   = "Docker images for NHL Coaching API and Pipeline"
  format        = "DOCKER"
}

output "artifact_registry_repo" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.nhl.repository_id}"
}
