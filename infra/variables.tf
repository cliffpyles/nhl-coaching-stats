variable "project_id" {
  type        = string
  description = "GCP project ID"
}

variable "region" {
  type        = string
  description = "GCP region (e.g. us-central1)"
  default     = "us-central1"
}

variable "environment" {
  type        = string
  description = "Environment (dev, staging, prod)"
  default     = "dev"
}

variable "api_image" {
  type        = string
  description = "API Cloud Run image URI (set by deploy)"
  default     = "gcr.io/cloudrun/placeholder"
}

variable "pipeline_image" {
  type        = string
  description = "Pipeline Cloud Run Job image URI (set by deploy)"
  default     = "gcr.io/cloudrun/placeholder"
}

variable "scheduler_cron" {
  type        = string
  description = "Cron expression for pipeline (default 6am daily)"
  default     = "0 6 * * *"
}

variable "bq_silver_dataset" {
  type    = string
  default = "nhl_silver"
}

variable "bq_gold_dataset" {
  type    = string
  default = "nhl_gold"
}

variable "gcs_bronze_bucket" {
  type    = string
  default = ""
}

variable "raw_retention_days" {
  type    = number
  default = 365
}
