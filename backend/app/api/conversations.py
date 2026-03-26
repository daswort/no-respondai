"""Conversation endpoints — list, detail, takeover, release, manual send."""

import logging
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.core.deps import get_current_business
from app.db import get_db
from app.services.whatsapp import WhatsAppClient

logger = logging.getLogger(__name__)
router = APIRouter()


class SendMessageRequest(BaseModel):
    text: str


@router.get("")
async def list_conversations(business: dict = Depends(get_current_business)):
    """List all conversations for the business, with latest message preview."""
    db = get_db()
    business_id = business["id"]

    # Get all contacts
    contacts_ref = db.collection("businesses").document(business_id).collection("contacts")
    contacts = []
    async for contact_doc in contacts_ref.stream():
        contact = contact_doc.to_dict()
        contact["id"] = contact_doc.id

        # Get active conversations for this contact
        convos_ref = contact_doc.reference.collection("conversations").where(
            "status", "in", ["active", "human_takeover"]
        )

        async for convo_doc in convos_ref.stream():
            convo = convo_doc.to_dict()
            convo["id"] = convo_doc.id
            convo["contact"] = contact

            # Get last message
            last_msg_query = (
                convo_doc.reference.collection("messages")
                .order_by("created_at", direction="DESCENDING")
                .limit(1)
            )
            last_msgs = [msg.to_dict() async for msg in last_msg_query.stream()]
            convo["last_message"] = last_msgs[0] if last_msgs else None

            contacts.append(convo)

    # Sort by updated_at descending
    contacts.sort(key=lambda c: c.get("updated_at", datetime.min), reverse=True)
    return {"conversations": contacts}


@router.get("/{contact_id}/{conversation_id}")
async def get_conversation(
    contact_id: str,
    conversation_id: str,
    business: dict = Depends(get_current_business),
):
    """Get full conversation history with messages."""
    db = get_db()
    business_id = business["id"]

    convo_ref = (
        db.collection("businesses")
        .document(business_id)
        .collection("contacts")
        .document(contact_id)
        .collection("conversations")
        .document(conversation_id)
    )

    convo_doc = await convo_ref.get()
    if not convo_doc.exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversación no encontrada",
        )

    # Load contact info
    contact_doc = await (
        db.collection("businesses")
        .document(business_id)
        .collection("contacts")
        .document(contact_id)
        .get()
    )

    # Load messages
    msgs_ref = convo_ref.collection("messages").order_by("created_at")
    messages = []
    async for msg_doc in msgs_ref.stream():
        msg = msg_doc.to_dict()
        msg["id"] = msg_doc.id
        messages.append(msg)

    return {
        "conversation": {**convo_doc.to_dict(), "id": convo_doc.id},
        "contact": {**contact_doc.to_dict(), "id": contact_doc.id} if contact_doc.exists else None,
        "messages": messages,
    }


@router.post("/{contact_id}/{conversation_id}/takeover")
async def takeover_conversation(
    contact_id: str,
    conversation_id: str,
    business: dict = Depends(get_current_business),
):
    """Human takes over the conversation — agent stops responding."""
    db = get_db()
    convo_ref = (
        db.collection("businesses")
        .document(business["id"])
        .collection("contacts")
        .document(contact_id)
        .collection("conversations")
        .document(conversation_id)
    )
    await convo_ref.update({"status": "human_takeover", "updated_at": datetime.now(UTC)})
    return {"status": "human_takeover"}


@router.post("/{contact_id}/{conversation_id}/release")
async def release_conversation(
    contact_id: str,
    conversation_id: str,
    business: dict = Depends(get_current_business),
):
    """Return control to the agent."""
    db = get_db()
    convo_ref = (
        db.collection("businesses")
        .document(business["id"])
        .collection("contacts")
        .document(contact_id)
        .collection("conversations")
        .document(conversation_id)
    )
    await convo_ref.update({"status": "active", "updated_at": datetime.now(UTC)})
    return {"status": "active"}


@router.post("/{contact_id}/{conversation_id}/send")
async def send_manual_message(
    contact_id: str,
    conversation_id: str,
    req: SendMessageRequest,
    business: dict = Depends(get_current_business),
):
    """Send a manual message (human intervention)."""
    db = get_db()
    business_id = business["id"]

    # Get contact wa_id
    contact_doc = await (
        db.collection("businesses")
        .document(business_id)
        .collection("contacts")
        .document(contact_id)
        .get()
    )

    if not contact_doc.exists:
        raise HTTPException(status_code=404, detail="Contacto no encontrado")

    contact = contact_doc.to_dict()

    # Send via WhatsApp
    wa_client = WhatsAppClient(
        phone_number_id=business["wa_phone_number_id"],
        access_token=business["wa_access_token"],
    )

    try:
        result = await wa_client.send_text_message(contact["wa_id"], req.text)
        wa_msg_id = result.get("messages", [{}])[0].get("id", "")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Error enviando mensaje: {e}")

    # Save message
    convo_ref = (
        db.collection("businesses")
        .document(business_id)
        .collection("contacts")
        .document(contact_id)
        .collection("conversations")
        .document(conversation_id)
    )

    msg_ref = convo_ref.collection("messages").document()
    await msg_ref.set({
        "direction": "outbound",
        "content": req.text,
        "wa_message_id": wa_msg_id,
        "is_from_agent": False,
        "created_at": datetime.now(UTC),
    })

    return {"status": "sent", "wa_message_id": wa_msg_id}
