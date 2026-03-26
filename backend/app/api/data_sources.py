"""Data Sources API — CRUD endpoints for managing business data sources.

Contracts from architecture doc:
  POST   /api/data-sources/upload        Upload Excel file
  GET    /api/data-sources               List all sources
  GET    /api/data-sources/{id}          Get source detail
  DELETE /api/data-sources/{id}          Delete source
  POST   /api/data-sources/{id}/sync     Force re-sync
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from pydantic import BaseModel

from app.core.deps import get_business_id
from app.db import get_db
from app.models import DataSource, DataSourceStatus
from app.repositories.firestore import DataSourceRepository
from app.repositories.storage import StorageRepository
from app.services.ingestion import IngestionService

logger = logging.getLogger(__name__)
router = APIRouter()


# ─── Response schemas ─────────────────────────────────────────────────────────


class DataSourceResponse(BaseModel):
    id: str
    name: str
    type: str
    status: str
    total_rows: int
    storage_path: str
    sheets: dict
    created_at: str | None = None


class DataSourceListResponse(BaseModel):
    data_sources: list[DataSourceResponse]
    count: int


# ─── Dependency: get services ────────────────────────────────────────────────


def _get_ds_repo() -> DataSourceRepository:
    return DataSourceRepository(get_db())


def _get_storage_repo() -> StorageRepository:
    return StorageRepository()


def _get_ingestion_service(
    ds_repo: DataSourceRepository = Depends(_get_ds_repo),
    storage_repo: StorageRepository = Depends(_get_storage_repo),
) -> IngestionService:
    return IngestionService(ds_repo, storage_repo)


# ─── Helpers ──────────────────────────────────────────────────────────────────


def _to_response(ds: DataSource) -> DataSourceResponse:
    return DataSourceResponse(
        id=ds.id,
        name=ds.name,
        type=ds.type.value,
        status=ds.status.value,
        total_rows=ds.total_rows,
        storage_path=ds.storage_path,
        sheets={k: v.model_dump() for k, v in ds.sheets.items()},
        created_at=ds.created_at.isoformat() if ds.created_at else None,
    )


# ─── Endpoints ────────────────────────────────────────────────────────────────


@router.post("/upload", response_model=DataSourceResponse, status_code=status.HTTP_201_CREATED)
async def upload_excel(
    file: UploadFile,
    business_id: str = Depends(get_business_id),
    ingestion: IngestionService = Depends(_get_ingestion_service),
):
    """Upload an Excel file, parse it to JSON, store in GCS and Firestore."""
    if not file.filename or not file.filename.endswith((".xlsx", ".xls")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Solo se aceptan archivos Excel (.xlsx, .xls)",
        )

    file_bytes = await file.read()
    if len(file_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo está vacío",
        )

    logger.info(
        "Uploading Excel '%s' (%d bytes) for business %s",
        file.filename, len(file_bytes), business_id,
    )

    try:
        data_source = await ingestion.ingest_excel(
            business_id=business_id,
            file_bytes=file_bytes,
            filename=file.filename,
        )
    except Exception as e:
        logger.error("Ingestion failed: %s", e, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Error al procesar el archivo: {e}",
        )

    return _to_response(data_source)


@router.get("", response_model=DataSourceListResponse)
async def list_data_sources(
    business_id: str = Depends(get_business_id),
    ds_repo: DataSourceRepository = Depends(_get_ds_repo),
):
    """List all data sources for the authenticated business."""
    sources = await ds_repo.list_all(business_id)
    return DataSourceListResponse(
        data_sources=[_to_response(ds) for ds in sources],
        count=len(sources),
    )


@router.get("/{source_id}", response_model=DataSourceResponse)
async def get_data_source(
    source_id: str,
    business_id: str = Depends(get_business_id),
    ds_repo: DataSourceRepository = Depends(_get_ds_repo),
):
    """Get detail of a single data source."""
    ds = await ds_repo.get(business_id, source_id)
    if not ds:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data source no encontrado",
        )
    return _to_response(ds)


@router.delete("/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_data_source(
    source_id: str,
    business_id: str = Depends(get_business_id),
    ds_repo: DataSourceRepository = Depends(_get_ds_repo),
    storage_repo: StorageRepository = Depends(_get_storage_repo),
):
    """Delete a data source (Firestore doc + GCS file)."""
    ds = await ds_repo.get(business_id, source_id)
    if not ds:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data source no encontrado",
        )

    # Delete GCS file (best-effort, don't fail if already gone)
    if ds.storage_path:
        try:
            # Extract filename from gs://bucket/biz_id/filename.json
            filename = ds.storage_path.rsplit("/", 1)[-1]
            await storage_repo.delete_file(business_id, filename)
        except Exception as e:
            logger.warning("Failed to delete GCS file: %s", e)

    await ds_repo.delete(business_id, source_id)
    logger.info("Deleted data source %s for business %s", source_id, business_id)


@router.post("/{source_id}/sync", response_model=DataSourceResponse)
async def sync_data_source(
    source_id: str,
    business_id: str = Depends(get_business_id),
    ds_repo: DataSourceRepository = Depends(_get_ds_repo),
):
    """Force re-sync of a data source (placeholder for future implementation)."""
    ds = await ds_repo.get(business_id, source_id)
    if not ds:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data source no encontrado",
        )

    if ds.status == DataSourceStatus.PROCESSING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El data source ya se está procesando",
        )

    # Mark as processing — actual re-sync logic is Phase 4 (Google Drive sync)
    await ds_repo.update_status(business_id, source_id, DataSourceStatus.PROCESSING)
    ds.status = DataSourceStatus.PROCESSING

    logger.info("Re-sync triggered for data source %s", source_id)
    return _to_response(ds)
