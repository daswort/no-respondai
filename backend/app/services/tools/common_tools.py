"""Common tools — always available regardless of business configuration.

Registered automatically when this module is imported.
"""

from datetime import UTC, datetime

from app.services.tools.registry import register_tool


@register_tool(
    name="obtener_fecha_hora",
    description="Obtiene la fecha y hora actual",
    requires=[],  # Always available
)
def obtener_fecha_hora_actual() -> str:
    """Obtiene la fecha y hora actual.

    Útil para saber qué día es hoy y calcular disponibilidades relativas
    como 'mañana', 'el próximo lunes', etc.
    """
    now = datetime.now(UTC)
    days_es = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    day_name = days_es[now.weekday()]
    return f"Hoy es {day_name} {now.strftime('%d/%m/%Y')}, hora actual: {now.strftime('%H:%M')} UTC"
