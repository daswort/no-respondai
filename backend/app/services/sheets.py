"""Google Sheets service — reads spreadsheets as raw text for the AI agent."""

import logging

import gspread

from app.config import settings

logger = logging.getLogger(__name__)

_client: gspread.Client | None = None


def _get_sheets_client() -> gspread.Client:
    """Return a singleton gspread client authenticated via service account."""
    global _client
    if _client is None:
        if not settings.google_service_account_file:
            raise RuntimeError(
                "GOOGLE_SERVICE_ACCOUNT_FILE not configured. "
                "Set it in .env to the path of your service account JSON."
            )
        _client = gspread.service_account(filename=settings.google_service_account_file)
    return _client


def read_spreadsheet(spreadsheet_id: str) -> str:
    """Read all worksheets from a Google Sheet and return as plain text.

    Template-agnostic: reads whatever format the client uses and returns
    it as pipe-separated tabular text that Gemini can interpret.
    """
    try:
        client = _get_sheets_client()
        spreadsheet = client.open_by_key(spreadsheet_id)
    except Exception as e:
        logger.error("Failed to open spreadsheet %s: %s", spreadsheet_id, e)
        return f"Error: no se pudo leer el spreadsheet ({e})"

    sections = []
    for worksheet in spreadsheet.worksheets():
        rows = worksheet.get_all_values()
        if not rows:
            continue

        section_lines = [f"=== Hoja: {worksheet.title} ==="]
        for row in rows:
            # Filter out completely empty rows
            if any(cell.strip() for cell in row):
                section_lines.append(" | ".join(cell.strip() for cell in row))

        sections.append("\n".join(section_lines))

    if not sections:
        return "El spreadsheet está vacío."

    return "\n\n".join(sections)


def append_row(spreadsheet_id: str, worksheet_name: str, row_data: list[str]) -> dict:
    """Append a row to a specific worksheet in the spreadsheet.

    Used by the agent to write appointments, patient records, etc.
    """
    try:
        client = _get_sheets_client()
        spreadsheet = client.open_by_key(spreadsheet_id)
        worksheet = spreadsheet.worksheet(worksheet_name)
        worksheet.append_row(row_data, value_input_option="USER_ENTERED")
        return {"status": "ok", "message": f"Fila agregada a '{worksheet_name}'"}
    except gspread.WorksheetNotFound:
        return {"status": "error", "message": f"Hoja '{worksheet_name}' no encontrada"}
    except Exception as e:
        logger.error("Failed to append row: %s", e)
        return {"status": "error", "message": str(e)}
