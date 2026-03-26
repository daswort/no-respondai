"""Ingestion service — parses uploaded files into cached JSON.

Flow: Excel bytes → openpyxl parse → JSON per sheet → GCS upload → Firestore metadata.
"""

import logging
import uuid
from datetime import UTC, datetime
from io import BytesIO

from openpyxl import load_workbook

from app.models import DataSource, DataSourceStatus, DataSourceType, SheetSchema, SyncMode
from app.repositories.firestore import DataSourceRepository
from app.repositories.storage import StorageRepository

logger = logging.getLogger(__name__)


class IngestionService:
    """Orchestrates file ingestion: parse, store JSON, save metadata."""

    def __init__(
        self,
        ds_repo: DataSourceRepository,
        storage_repo: StorageRepository,
    ) -> None:
        self._ds_repo = ds_repo
        self._storage_repo = storage_repo

    async def ingest_excel(
        self,
        business_id: str,
        file_bytes: bytes,
        filename: str,
        name: str | None = None,
    ) -> DataSource:
        """Parse an Excel file and store the result as cached JSON.

        1. Parse with openpyxl (all sheets)
        2. Upload JSON to GCS under the business prefix
        3. Create a data_source document in Firestore with schema metadata

        Returns the created DataSource with status=ready.
        """
        display_name = name or filename.rsplit(".", 1)[0]

        # 1. Parse Excel → structured dict
        parsed_data, sheets_schema, total_rows = self._parse_excel(file_bytes)

        # 2. Upload JSON to Cloud Storage
        json_filename = f"{uuid.uuid4().hex[:12]}_{filename.replace('.xlsx', '.json')}"
        storage_uri = await self._storage_repo.upload_json(
            business_id=business_id,
            filename=json_filename,
            data=parsed_data,
        )

        # 3. Create metadata in Firestore
        data_source = DataSource(
            type=DataSourceType.EXCEL,
            name=display_name,
            storage_path=storage_uri,
            sheets=sheets_schema,
            total_rows=total_rows,
            status=DataSourceStatus.READY,
            sync_mode=SyncMode.MANUAL,
            last_synced_at=datetime.now(UTC),
        )

        created = await self._ds_repo.create(business_id, data_source)
        logger.info(
            "Ingested '%s' for business %s: %d rows across %d sheets → %s",
            display_name, business_id, total_rows, len(sheets_schema), storage_uri,
        )
        return created

    @staticmethod
    def _parse_excel(file_bytes: bytes) -> tuple[dict, dict[str, SheetSchema], int]:
        """Parse Excel bytes into a JSON-serializable dict.

        Returns:
            - parsed_data: {sheet_name: [{col: val, ...}, ...], ...}
            - sheets_schema: {sheet_name: SheetSchema, ...}
            - total_rows: sum of all rows across sheets
        """
        wb = load_workbook(BytesIO(file_bytes), read_only=True, data_only=True)

        parsed_data: dict[str, list[dict]] = {}
        sheets_schema: dict[str, SheetSchema] = {}
        total_rows = 0

        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            rows = list(ws.iter_rows(values_only=True))

            if not rows:
                continue

            # First row = headers
            headers = [str(h).strip() if h else f"col_{i}" for i, h in enumerate(rows[0])]

            # Remaining rows → list of dicts
            data_rows: list[dict] = []
            for row in rows[1:]:
                # Skip completely empty rows
                if not any(cell is not None for cell in row):
                    continue
                record = {}
                for i, value in enumerate(row):
                    if i < len(headers):
                        # Convert to string for JSON serialization
                        record[headers[i]] = str(value) if value is not None else ""
                data_rows.append(record)

            parsed_data[sheet_name] = data_rows
            sheets_schema[sheet_name] = SheetSchema(
                headers=headers,
                row_count=len(data_rows),
            )
            total_rows += len(data_rows)

        wb.close()
        return parsed_data, sheets_schema, total_rows
