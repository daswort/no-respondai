# =============================================================================
# Firestore Database (Native mode)
# =============================================================================

resource "google_firestore_database" "main" {
  project     = var.project_id
  name        = "(default)"
  location_id = var.region
  type        = "FIRESTORE_NATIVE"

  depends_on = [google_project_service.apis["firestore.googleapis.com"]]
}

# =============================================================================
# Firestore Indexes for common queries
# =============================================================================
# Single-field indexes (e.g., wa_id) are created automatically by Firestore.
# Add composite indexes here only when needed for multi-field queries.
