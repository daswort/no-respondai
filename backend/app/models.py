"""Domain models — Pydantic schemas for No-RespondAI entities."""

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field

# ─── Enums ────────────────────────────────────────────────────────────────────


class DataSourceType(StrEnum):
    EXCEL = "excel"
    GOOGLE_SHEET = "google_sheet"
    GOOGLE_DRIVE = "google_drive"


class DataSourceStatus(StrEnum):
    READY = "ready"
    PROCESSING = "processing"
    ERROR = "error"


class SyncMode(StrEnum):
    MANUAL = "manual"
    ON_CHANGE = "on_change"
    HOURLY = "hourly"


# ─── Data Source ──────────────────────────────────────────────────────────────


class SheetSchema(BaseModel):
    """Schema for a single sheet within a data source."""

    headers: list[str]
    row_count: int


class DataSource(BaseModel):
    """Metadata for a data source — stored in Firestore.

    Path: /businesses/{biz_id}/data_sources/{source_id}
    """

    id: str = ""
    type: DataSourceType
    name: str
    origin_url: str = ""
    storage_path: str = ""  # gs://bucket/biz_id/filename.json
    sheets: dict[str, SheetSchema] = Field(default_factory=dict)
    total_rows: int = 0
    status: DataSourceStatus = DataSourceStatus.PROCESSING
    sync_mode: SyncMode = SyncMode.MANUAL
    last_synced_at: datetime | None = None
    created_at: datetime | None = None


# ─── Business Config ─────────────────────────────────────────────────────────


class IntegrationConfig(BaseModel):
    """Configuration for an external integration (calendar, CRM, etc.)."""

    provider: str  # e.g. "google_calendar", "calendly", "agendapro"
    calendar_id: str = ""
    api_key: str = ""
    extra: dict = Field(default_factory=dict)


class BusinessConfig(BaseModel):
    """Typed representation of a business document in Firestore.

    Path: /businesses/{biz_id}
    """

    id: str = ""
    name: str = ""
    tone: str = "friendly"
    agent_active: bool = True
    custom_rules: str = ""

    # WhatsApp credentials (per-tenant)
    wa_phone_number_id: str = ""
    wa_access_token: str = ""

    # Legacy: direct spreadsheet link (PoC compat)
    spreadsheet_id: str = ""

    # Integrations keyed by type: {"calendar": IntegrationConfig, ...}
    integrations: dict[str, IntegrationConfig] = Field(default_factory=dict)

    # Computed: list of active data_source IDs (populated at runtime)
    active_data_sources: list[str] = Field(default_factory=list)
