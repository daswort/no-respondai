# =============================================================================
# Outputs
# =============================================================================

output "backend_url" {
  description = "Cloud Run backend URL (use as WhatsApp webhook URL)"
  value       = var.backend_image != "" ? google_cloud_run_v2_service.backend[0].uri : "not deployed yet"
}

output "backend_service_account" {
  description = "Backend service account email"
  value       = google_service_account.backend.email
}

output "artifact_registry_url" {
  description = "Docker registry URL for pushing images"
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/no-respondai"
}

output "webhook_url" {
  description = "Full webhook URL to configure in Meta WhatsApp dashboard"
  value       = var.backend_image != "" ? "${google_cloud_run_v2_service.backend[0].uri}/webhook" : "not deployed yet"
}
