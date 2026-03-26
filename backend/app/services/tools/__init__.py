"""Dynamic Tool Registry and tool implementations for the AI agent.

Backward-compatible: re-exports AGENT_TOOLS and set_tool_context
so existing code (agent.py) keeps working without changes.
"""

# Import tool modules to trigger @register_tool auto-registration
from app.services.tools import calendar_tools, common_tools, data_tools  # noqa: F401
from app.services.tools.common_tools import obtener_fecha_hora_actual
from app.services.tools.data_tools import set_data_tool_context
from app.services.tools.registry import ToolRegistry, get_tools_for_business

# ── Backward compatibility with old tools.py ──────────────────────────────────
# agent.py imports: from app.services.tools import AGENT_TOOLS, set_tool_context

# Legacy tool list — kept for PoC compat until agent.py migrates to the registry
AGENT_TOOLS = [
    data_tools.consultar_datos,
    calendar_tools.crear_agendamiento,
    obtener_fecha_hora_actual,
]


def set_tool_context(
    spreadsheet_id: str = "",
    business_id: str = "",
    contact_phone: str = "",
) -> None:
    """Legacy shim — forwards to the new per-module context setters."""
    set_data_tool_context(business_id=business_id, spreadsheet_id=spreadsheet_id)


__all__ = [
    "ToolRegistry",
    "get_tools_for_business",
    "AGENT_TOOLS",
    "set_tool_context",
]
