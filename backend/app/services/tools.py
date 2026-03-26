"""Tool functions for Gemini automatic function calling.

These are plain Python functions that Gemini can invoke during a conversation.
They MUST be synchronous (google-genai auto function calling requirement).
The agent wraps the Gemini call in asyncio.to_thread() so these don't block.
"""

import logging
from datetime import UTC, datetime

from app.services.sheets import append_row, read_spreadsheet

logger = logging.getLogger(__name__)

# These will be set by the agent before calling Gemini,
# so the tools have access to the business context.
_context: dict = {}


def set_tool_context(
    spreadsheet_id: str = "",
    business_id: str = "",
    contact_phone: str = "",
) -> None:
    """Set the context that tools need to operate. Called before Gemini invocation."""
    global _context
    _context = {
        "spreadsheet_id": spreadsheet_id,
        "business_id": business_id,
        "contact_phone": contact_phone,
    }


def leer_informacion_negocio() -> str:
    """Lee toda la información del negocio desde Google Sheets.

    Retorna el contenido completo de todas las hojas del spreadsheet
    incluyendo profesionales, horarios, servicios, y citas existentes.
    Usar esta función cuando el paciente pregunte por disponibilidad,
    profesionales, servicios, o cualquier info del negocio.
    """
    spreadsheet_id = _context.get("spreadsheet_id", "")
    if not spreadsheet_id:
        return "No hay spreadsheet configurado para este negocio."

    logger.info("🔧 TOOL CALLED: leer_informacion_negocio (spreadsheet=%s)", spreadsheet_id)
    result = read_spreadsheet(spreadsheet_id)
    logger.info("🔧 TOOL RESULT: %d chars returned from spreadsheet", len(result))
    return result


def agregar_fila_spreadsheet(nombre_hoja: str, datos: str) -> str:
    """Agrega una fila a una hoja específica del spreadsheet del negocio.

    Args:
        nombre_hoja: Nombre exacto de la hoja destino (ej: 'Citas', 'Pacientes')
        datos: Valores separados por coma para la nueva fila
               (ej: '2026-03-26, 10:00, Dra. López, María, Ansiedad')

    Returns:
        Confirmación o error de la operación.
    """
    spreadsheet_id = _context.get("spreadsheet_id", "")
    if not spreadsheet_id:
        return "Error: no hay spreadsheet configurado."

    row_data = [cell.strip() for cell in datos.split(",")]
    result = append_row(spreadsheet_id, nombre_hoja, row_data)

    if result["status"] == "ok":
        logger.info("Row appended to '%s': %s", nombre_hoja, row_data)
        return f"Fila agregada exitosamente a la hoja '{nombre_hoja}'."
    else:
        return f"Error al agregar fila: {result['message']}"


def obtener_fecha_hora_actual() -> str:
    """Obtiene la fecha y hora actual.

    Útil para saber qué día es hoy y calcular disponibilidades relativas
    como 'mañana', 'el próximo lunes', etc.
    """
    now = datetime.now(UTC)
    days_es = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    day_name = days_es[now.weekday()]
    return f"Hoy es {day_name} {now.strftime('%d/%m/%Y')}, hora actual: {now.strftime('%H:%M')} UTC"


# List of all tool functions to pass to Gemini
AGENT_TOOLS = [
    leer_informacion_negocio,
    agregar_fila_spreadsheet,
    obtener_fecha_hora_actual,
]
