# =============================================================================
# Artifact Registry — Docker image repository
# =============================================================================

resource "google_artifact_registry_repository" "backend" {
  location      = var.region
  repository_id = "no-respondai"
  format        = "DOCKER"
  description   = "No-RespondAI backend Docker images"

  depends_on = [google_project_service.apis["artifactregistry.googleapis.com"]]
}
