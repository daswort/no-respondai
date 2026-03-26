"""Business settings endpoints — agent config, tone, WhatsApp credentials."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.deps import get_current_business
from app.db import get_db

router = APIRouter()


class SettingsUpdate(BaseModel):
    name: str | None = None
    tone: str | None = None  # "formal" | "friendly" | "salesman"
    agent_active: bool | None = None
    custom_rules: str | None = None
    wa_phone_number_id: str | None = None
    wa_access_token: str | None = None
    spreadsheet_id: str | None = None


class DashboardStats(BaseModel):
    total_contacts: int = 0
    active_conversations: int = 0
    agent_active: bool = False


@router.get("")
async def get_settings(business: dict = Depends(get_current_business)):
    """Get current business settings."""
    # Don't expose hashed_password or sensitive tokens fully
    safe_fields = {
        "id": business["id"],
        "name": business.get("name", ""),
        "owner_email": business.get("owner_email", ""),
        "tone": business.get("tone", "friendly"),
        "agent_active": business.get("agent_active", False),
        "custom_rules": business.get("custom_rules", ""),
        "wa_phone_number_id": business.get("wa_phone_number_id", ""),
        "wa_configured": bool(business.get("wa_access_token")),
        "spreadsheet_id": business.get("spreadsheet_id", ""),
    }
    return {"settings": safe_fields}


@router.put("")
async def update_settings(
    req: SettingsUpdate,
    business: dict = Depends(get_current_business),
):
    """Update business settings."""
    db = get_db()
    update_data = {k: v for k, v in req.model_dump().items() if v is not None}

    if update_data:
        doc_ref = db.collection("businesses").document(business["id"])
        await doc_ref.update(update_data)

    return {"status": "updated", "updated_fields": list(update_data.keys())}


@router.get("/stats")
async def get_dashboard_stats(business: dict = Depends(get_current_business)):
    """Get basic dashboard statistics."""
    db = get_db()
    business_id = business["id"]

    # Count contacts
    contacts_ref = db.collection("businesses").document(business_id).collection("contacts")
    contacts = [doc async for doc in contacts_ref.stream()]
    total_contacts = len(contacts)

    # Count active conversations
    active_convos = 0
    for contact_doc in contacts:
        convos_ref = contact_doc.reference.collection("conversations").where(
            "status", "in", ["active", "human_takeover"]
        )
        active_convos += len([doc async for doc in convos_ref.stream()])

    return DashboardStats(
        total_contacts=total_contacts,
        active_conversations=active_convos,
        agent_active=business.get("agent_active", False),
    )
