"""Calendar tool — creates appointments via external calendar APIs.

Only available when the business has an "integration:calendar" configured.
Registered automatically when this module is imported.
"""

from app.services.tools.registry import register_tool


@register_tool(
    name="crear_agendamiento",
    description="Crea una cita/reserva en la agenda del negocio",
    requires=["integration:calendar"],
)
def crear_agendamiento(
    profesional: str,
    fecha: str,
    hora: str,
    nombre_paciente: str,
    motivo: str,
) -> str:
    """Crea una cita en la agenda del negocio.

    Args:
        profesional: Nombre exacto del profesional (ej: 'Lic. Valeria Ríos')
        fecha: Fecha en formato DD/MM/YYYY
        hora: Hora en formato HH:MM
        nombre_paciente: Nombre completo del paciente
        motivo: Motivo de la consulta

    Returns:
        Confirmación de la cita creada o error.
    """
    # TODO(Phase 4): Implement actual calendar API integration
    # The implementation will:
    # 1. Verify real-time availability via the calendar provider
    # 2. Create the appointment in the external system (Google Calendar / Calendly / etc.)
    # 3. Return confirmation or specific error
    return (
        f"[crear_agendamiento] Solicitud recibida: "
        f"{nombre_paciente} con {profesional} el {fecha} a las {hora}. "
        f"Motivo: {motivo}. "
        "Integración con API de calendario pendiente (Fase 4)."
    )
