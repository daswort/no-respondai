# =============================================================================
# Cloud Run — Backend service
# =============================================================================

resource "google_cloud_run_v2_service" "backend" {
  count    = var.backend_image != "" ? 1 : 0
  name     = "no-respondai-backend"
  location = var.region
  project  = var.project_id

  template {
    service_account = google_service_account.backend.email

    scaling {
      min_instance_count = 0  # Scale to zero for cost savings
      max_instance_count = 2  # Limit to stay within free tier
    }

    containers {
      image = var.backend_image != "" ? var.backend_image : "${var.region}-docker.pkg.dev/${var.project_id}/no-respondai/backend:latest"

      ports {
        container_port = 8080
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
        cpu_idle = true  # CPU is only allocated during request processing
      }

      # Environment variables
      env {
        name  = "GCP_PROJECT_ID"
        value = var.project_id
      }

      env {
        name  = "WA_VERIFY_TOKEN"
        value = var.wa_verify_token
      }

      env {
        name = "GEMINI_API_KEY"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.gemini_api_key.secret_id
            version = "latest"
          }
        }
      }

      env {
        name = "JWT_SECRET_KEY"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.jwt_secret.secret_id
            version = "latest"
          }
        }
      }
    }
  }

  depends_on = [
    google_project_service.apis["run.googleapis.com"],
    google_secret_manager_secret_version.jwt_secret,
  ]
}

# Allow public access (for WhatsApp webhooks)
resource "google_cloud_run_v2_service_iam_member" "public" {
  count    = var.backend_image != "" ? 1 : 0
  project  = var.project_id
  location = var.region
  name     = google_cloud_run_v2_service.backend[0].name
  role     = "roles/run.invoker"
  member   = "allUsers"
}
