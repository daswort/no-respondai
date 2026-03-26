"""Firestore repository — multi-tenant data access for data sources.

Every method requires business_id to enforce tenant isolation.
Uses the async Firestore client from app.db.
"""

from datetime import UTC, datetime

from google.cloud.firestore import AsyncClient

from app.models import DataSource, DataSourceStatus


class DataSourceRepository:
    """CRUD for /businesses/{biz_id}/data_sources/{source_id}."""

    def __init__(self, db: AsyncClient) -> None:
        self._db = db

    def _collection(self, business_id: str):
        """Returns the data_sources subcollection ref for a business."""
        return (
            self._db.collection("businesses")
            .document(business_id)
            .collection("data_sources")
        )

    async def create(self, business_id: str, data_source: DataSource) -> DataSource:
        """Create a new data source document. Returns it with the generated ID."""
        ref = self._collection(business_id).document()
        data = data_source.model_dump(exclude={"id"}, exclude_none=True)
        data["created_at"] = datetime.now(UTC)
        await ref.set(data)
        data_source.id = ref.id
        return data_source

    async def get(self, business_id: str, source_id: str) -> DataSource | None:
        """Get a single data source by ID, or None if not found."""
        doc = await self._collection(business_id).document(source_id).get()
        if not doc.exists:
            return None
        return DataSource(id=doc.id, **doc.to_dict())

    async def list_all(self, business_id: str) -> list[DataSource]:
        """List all data sources for a business."""
        docs = self._collection(business_id).stream()
        return [DataSource(id=doc.id, **doc.to_dict()) async for doc in docs]

    async def update_status(
        self,
        business_id: str,
        source_id: str,
        status: DataSourceStatus,
        **extra_fields,
    ) -> None:
        """Update the status (and optionally other fields) of a data source."""
        update = {"status": status.value, **extra_fields}
        await self._collection(business_id).document(source_id).update(update)

    async def delete(self, business_id: str, source_id: str) -> None:
        """Delete a data source document."""
        await self._collection(business_id).document(source_id).delete()
