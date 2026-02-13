output "api_url" {
  description = "URL of the deployed API (Cloud Run)"
  value       = module.api.service_url
}

output "bronze_bucket_name" {
  description = "GCS bucket name for Bronze layer"
  value       = module.storage.bronze_bucket_name
}

output "pipeline_job_name" {
  description = "Cloud Run Job name for pipeline"
  value       = module.pipeline.job_name
}
