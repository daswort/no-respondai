// ============================================================
// No-RespondAI — API Type Contracts
// Based on architecture.md payloads & Firestore models
// ============================================================

// ── Data Source Types ──────────────────────────────────────────

export type DataSourceType = "excel" | "google_sheet" | "google_drive";
export type DataSourceStatus = "ready" | "processing" | "error";
export type SyncMode = "manual" | "on_change" | "hourly";

export interface SheetSchema {
  headers: string[];
  row_count: number;
}

export interface DataSource {
  id: string;
  name: string;
  type: DataSourceType;
  status: DataSourceStatus;
  origin_url?: string;
  storage_path?: string;
  sheets?: Record<string, SheetSchema>;
  total_rows: number | null;
  sync_mode: SyncMode;
  last_synced_at: string | null;
  created_at: string;
}

/** POST /api/data-sources/upload → Response 201 */
export interface DataSourceUploadResponse {
  id: string;
  name: string;
  type: "excel";
  status: "processing";
  schema: null;
  row_count: null;
}

/** POST /api/data-sources/connect-drive → Request body */
export interface ConnectDriveRequest {
  file_id: string;
  sync_mode: SyncMode;
}

// ── Settings Types ─────────────────────────────────────────────

export type AgentTone = "formal" | "friendly" | "salesman";

export interface CalendarIntegration {
  provider: "google_calendar" | "calendly" | "agendapro";
  calendar_id: string;
}

export interface BusinessSettings {
  name: string;
  tone: AgentTone;
  agent_active: boolean;
  custom_rules: string;
  integrations: {
    calendar?: CalendarIntegration;
  };
}

// ── Conversations Types ────────────────────────────────────────

export type ConversationStatus = "active" | "closed" | "takeover";

export interface Conversation {
  id: string;
  contact_name: string;
  contact_phone: string;
  status: ConversationStatus;
  last_message: string;
  last_message_at: string;
  message_count: number;
  created_at: string;
}

export interface Message {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  timestamp: string;
}

// ── Dashboard Metrics ──────────────────────────────────────────

export interface DashboardMetrics {
  active_conversations: number;
  total_contacts: number;
  messages_today: number;
  agent_active: boolean;
}

// ── Auth Types ─────────────────────────────────────────────────

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  business_name: string;
}

export interface AuthUser {
  id: string;
  email: string;
  business_id: string;
  business_name: string;
}

/** POST /api/auth/login | /api/auth/register → Response */
export interface AuthResponse {
  access_token: string;
  token_type: string;
  business_id: string;
  business_name: string;
}

// ── Generic API Response wrapper ───────────────────────────────

export interface ApiError {
  detail: string;
  status_code: number;
}
