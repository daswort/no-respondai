# =============================================================================
# No-RespondAI — Terraform Infrastructure
# GCP: Cloud Run + Firestore + Secret Manager + Artifact Registry
# =============================================================================

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }

  # TODO: Once GCS bucket is created, uncomment for remote state
  # backend "gcs" {
  #   bucket = "no-respondai-tfstate"
  #   prefix = "terraform/state"
  # }
}

provider "google" {
  project = var.project_id
  region  = var.region
}
