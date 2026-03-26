"""Data query tool — reads business data from spreadsheet or cached JSON.

Dual-mode: reads from Google Sheets (PoC compat) or from cached JSON in GCS.
The tool context determines which source to use.
Registered automatically when this module is imported.
"""

import logging

from app.services.sheets import read_spreadsheet
from app.services.tools.registry import register_tool

logger = logging.getLogger(__name__)

# Tool context — set by the agent before each Gemini invocation
_context: dict = {}


def set_data_tool_context(
    business_id: str = "",
    spreadsheet_id: str = "",
) -> None:
    """Set the context for data tools. Called before Gemini invocation."""
    global _context
    _context = {
        "business_id": business_id,
        "spreadsheet_id": spreadsheet_id,
    }


@register_tool(
    name="consultar_datos",
    description="Consulta los datos del negocio (agenda, servicios, precios, etc.)",
    requires=[],  # Always available — tool itself checks for data
)
def consultar_datos(pregunta: str) -> str:
    """Consulta los datos del negocio para responder una pregunta.

    Args:
        pregunta: Descripción de lo que necesitas saber
                  (ej: 'horarios disponibles del jueves', 'servicios con precio')

    Returns:
        Datos relevantes del negocio en formato texto.
    """
    business_id = _context.get("business_id", "")
    spreadsheet_id = _context.get("spreadsheet_id", "")

    logger.info(
        "🔧 consultar_datos called: pregunta='%s', business=%s, sheet=%s",
        pregunta, business_id, spreadsheet_id,
    )

    # ── Strategy 1: Google Sheets (PoC compat) ───────────────────────────
    # If the business has a spreadsheet_id configured, read from Sheets directly.
    # This keeps the current PoC working while we migrate to GCS JSON.
    if spreadsheet_id:
        result = read_spreadsheet(spreadsheet_id)
        logger.info(
            "🔧 consultar_datos returned %d chars from spreadsheet",
            len(result),
        )
        return result

    # ── Strategy 2: Cached JSON in GCS (future) ─────────────────────────
    # TODO(Phase 2 complete): Read from GCS when data sources exist
    # 1. Load active data_sources from Firestore for this business
    # 2. For small datasets (<500 rows): return full text
    # 3. For medium datasets: return headers + sample

    if not business_id:
        return "Error: no hay datos configurados para este negocio."

    return (
        "No hay datos cargados aún para este negocio. "
        "Pide al administrador que suba un archivo Excel o conecte un Google Sheet."
    )
