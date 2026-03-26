"""Cloud Storage repository — JSON file access with multi-tenant isolation.

All paths are prefixed with business_id to guarantee data separation:
  gs://bucket/{business_id}/filename.json
"""

import json
import logging

from google.cloud import storage

from app.config import settings

logger = logging.getLogger(__name__)

# Module-level singleton (Cloud Storage client is thread-safe)
_client: storage.Client | None = None


def _get_client() -> storage.Client:
    global _client
    if _client is None:
        _client = storage.Client(project=settings.gcp_project_id or None)
    return _client


class StorageRepository:
    """Upload/download JSON files to Cloud Storage, isolated by business_id."""

    def __init__(self, bucket_name: str | None = None) -> None:
        self._bucket_name = bucket_name or settings.gcs_bucket_name

    def _blob_path(self, business_id: str, filename: str) -> str:
        """Build a tenant-isolated blob path."""
        return f"{business_id}/{filename}"

    async def upload_json(
        self,
        business_id: str,
        filename: str,
        data: dict | list,
    ) -> str:
        """Upload a JSON-serializable object to GCS.

        Returns the full gs:// URI of the uploaded file.
        Note: google-cloud-storage is sync; we keep the interface async-friendly
        so callers can wrap in asyncio.to_thread if needed.
        """
        client = _get_client()
        bucket = client.bucket(self._bucket_name)
        blob_path = self._blob_path(business_id, filename)
        blob = bucket.blob(blob_path)

        json_bytes = json.dumps(data, ensure_ascii=False, default=str).encode("utf-8")
        blob.upload_from_string(json_bytes, content_type="application/json")

        uri = f"gs://{self._bucket_name}/{blob_path}"
        logger.info("Uploaded %d bytes to %s", len(json_bytes), uri)
        return uri

    async def download_json(self, business_id: str, filename: str) -> dict | list:
        """Download and parse a JSON file from GCS."""
        client = _get_client()
        bucket = client.bucket(self._bucket_name)
        blob_path = self._blob_path(business_id, filename)
        blob = bucket.blob(blob_path)

        raw = blob.download_as_text(encoding="utf-8")
        return json.loads(raw)

    async def delete_file(self, business_id: str, filename: str) -> None:
        """Delete a file from GCS."""
        client = _get_client()
        bucket = client.bucket(self._bucket_name)
        blob_path = self._blob_path(business_id, filename)
        blob = bucket.blob(blob_path)
        blob.delete()
        logger.info("Deleted gs://%s/%s", self._bucket_name, blob_path)
