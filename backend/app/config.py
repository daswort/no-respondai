"""Application configuration via environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """All config is loaded from environment variables or .env file."""

    # --- App ---
    app_name: str = "No-RespondAI"
    debug: bool = False

    # --- Auth ---
    jwt_secret_key: str = "CHANGE-ME-IN-PRODUCTION"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60 * 24 * 7  # 7 days

    # --- WhatsApp Cloud API ---
    wa_verify_token: str = "no-respondai-verify-token"
    wa_phone_number_id: str = ""
    wa_access_token: str = ""
    wa_api_version: str = "v21.0"
    wa_api_base_url: str = "https://graph.facebook.com"

    # --- Gemini ---
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash-lite"

    # --- Agent ---
    agent_response_delay_min: int = 5  # seconds
    agent_response_delay_max: int = 15  # seconds

    # --- GCP ---
    gcp_project_id: str = ""
    firestore_database: str = "(default)"
    firestore_emulator_host: str = ""

    # --- Google Cloud Storage ---
    gcs_bucket_name: str = "no-respondai-files"

    # --- Google Sheets ---
    google_service_account_file: str = ""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
