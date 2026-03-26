"""Core AI Agent — the brain of No-RespondAI.

Orchestrates: receive → context → AI response (with tools) → send via WhatsApp.
"""

import asyncio
import logging
import random
from datetime import UTC, datetime

from app.config import settings
from app.db import get_db
from app.services.gemini import generate_with_tools
from app.services.prompts import build_conversation_messages, build_system_prompt
from app.services.tools import AGENT_TOOLS, set_tool_context
from app.services.whatsapp import WhatsAppClient

logger = logging.getLogger(__name__)

# Maximum messages to include in conversation context
MAX_HISTORY_MESSAGES = 20


async def process_incoming_message(
    business_id: str,
    sender_wa_id: str,
    sender_name: str,
    message_text: str,
    wa_message_id: str,
) -> None:
    """
    Full agent pipeline:
    1. Find/create contact
    2. Find/create conversation
    3. Save inbound message
    4. Check if agent is active
    5. Build context & generate AI response (with function calling)
    6. Simulate human delay
    7. Send response via WhatsApp
    8. Save outbound message
    """
    db = get_db()

    # --- Load business ---
    business_doc = await db.collection("businesses").document(business_id).get()
    if not business_doc.exists:
        logger.error("Business %s not found", business_id)
        return

    business = business_doc.to_dict()

    # --- Find or create contact ---
    contact_ref, contact_data = await _find_or_create_contact(
        db, business_id, sender_wa_id, sender_name
    )

    # --- Find or create active conversation ---
    convo_ref, convo_data = await _find_or_create_conversation(
        db, business_id, contact_ref.id
    )

    # --- Save inbound message ---
    now = datetime.now(UTC)
    msg_ref = convo_ref.collection("messages").document()
    await msg_ref.set({
        "direction": "inbound",
        "content": message_text,
        "wa_message_id": wa_message_id,
        "is_from_agent": False,
        "created_at": now,
    })

    await convo_ref.update({
        "message_count": (convo_data.get("message_count", 0) + 1),
        "updated_at": now,
    })
    await contact_ref.update({"last_message_at": now})

    # --- Check if agent is active ---
    if not business.get("agent_active", True):
        logger.info("Agent is paused for business %s, skipping response", business_id)
        return

    # Check if conversation is in human_takeover mode
    convo_status = convo_data.get("status", "active")
    if convo_status == "human_takeover":
        logger.info("Conversation %s is in human takeover, skipping", convo_ref.id)
        return

    # --- Load context ---
    products = await _load_products(db, business_id)
    history = await _load_conversation_history(convo_ref)

    # --- Build prompt & generate response with tools ---
    system_prompt = build_system_prompt(
        business_name=business.get("name", ""),
        tone=business.get("tone", "friendly"),
        products=products,
        contact_name=contact_data.get("name", sender_name),
        contact_phone=sender_wa_id,
        contact_notes=contact_data.get("notes", ""),
        custom_rules=business.get("custom_rules", ""),
    )

    conversation_messages = build_conversation_messages(history)

    # Set tool context so tools can access business spreadsheet
    spreadsheet_id = business.get("spreadsheet_id", "")
    set_tool_context(
        spreadsheet_id=spreadsheet_id,
        business_id=business_id,
        contact_phone=sender_wa_id,
    )

    try:
        # generate_with_tools is sync (auto function calling requirement)
        # so we run it in a thread to not block the async event loop
        ai_response = await asyncio.to_thread(
            generate_with_tools,
            system_prompt,
            conversation_messages,
            AGENT_TOOLS,
        )
    except Exception as e:
        logger.error("Gemini API error: %s", e, exc_info=True)
        ai_response = (
            "Disculpa, tuve un problema técnico. "
            "¿Podrías repetir tu consulta en un momento?"
        )

    if not ai_response:
        logger.warning("Empty response from Gemini, skipping")
        return

    # --- Simulate human delay ---
    delay = random.randint(
        settings.agent_response_delay_min,
        settings.agent_response_delay_max,
    )
    logger.info("Waiting %d seconds before responding (human delay)", delay)
    await asyncio.sleep(delay)

    # --- Send via WhatsApp ---
    wa_client = WhatsAppClient(
        phone_number_id=business.get("wa_phone_number_id") or settings.wa_phone_number_id,
        access_token=business.get("wa_access_token") or settings.wa_access_token,
    )

    try:
        send_result = await wa_client.send_text_message(sender_wa_id, ai_response)
        sent_wa_id = send_result.get("messages", [{}])[0].get("id", "")
    except Exception as e:
        logger.error("Failed to send WhatsApp message: %s", e)
        return

    # --- Save outbound message ---
    out_msg_ref = convo_ref.collection("messages").document()
    await out_msg_ref.set({
        "direction": "outbound",
        "content": ai_response,
        "wa_message_id": sent_wa_id,
        "is_from_agent": True,
        "created_at": datetime.now(UTC),
    })

    await convo_ref.update({
        "message_count": (convo_data.get("message_count", 0) + 2),
        "updated_at": datetime.now(UTC),
    })

    # --- Mark original message as read ---
    try:
        await wa_client.mark_as_read(wa_message_id)
    except Exception:
        pass  # non-critical

    logger.info(
        "Agent responded to %s in conversation %s (delay: %ds)",
        sender_wa_id, convo_ref.id, delay,
    )


async def _find_or_create_contact(db, business_id: str, wa_id: str, name: str):
    """Find existing contact by wa_id or create a new one."""
    contacts_ref = db.collection("businesses").document(business_id).collection("contacts")

    # Query by wa_id
    query = contacts_ref.where("wa_id", "==", wa_id).limit(1)
    docs = [doc async for doc in query.stream()]

    if docs:
        return docs[0].reference, docs[0].to_dict()

    # Create new contact
    now = datetime.now(UTC)
    new_contact = {
        "wa_id": wa_id,
        "name": name,
        "phone": wa_id,
        "notes": "",
        "tags": [],
        "first_contact_at": now,
        "last_message_at": now,
    }
    doc_ref = contacts_ref.document()
    await doc_ref.set(new_contact)
    return doc_ref, new_contact


async def _find_or_create_conversation(db, business_id: str, contact_id: str):
    """Find active conversation with contact or create new one."""
    convos_ref = (
        db.collection("businesses")
        .document(business_id)
        .collection("contacts")
        .document(contact_id)
        .collection("conversations")
    )

    # Find active conversation
    query = convos_ref.where("status", "in", ["active", "human_takeover"]).limit(1)
    docs = [doc async for doc in query.stream()]

    if docs:
        return docs[0].reference, docs[0].to_dict()

    # Create new conversation
    now = datetime.now(UTC)
    new_convo = {
        "status": "active",
        "message_count": 0,
        "created_at": now,
        "updated_at": now,
    }
    doc_ref = convos_ref.document()
    await doc_ref.set(new_convo)
    return doc_ref, new_convo


async def _load_products(db, business_id: str) -> list[dict]:
    """Load active products for the business."""
    products_ref = (
        db.collection("businesses")
        .document(business_id)
        .collection("products")
        .where("is_active", "==", True)
    )
    return [doc.to_dict() async for doc in products_ref.stream()]


async def _load_conversation_history(convo_ref, limit: int = MAX_HISTORY_MESSAGES) -> list[dict]:
    """Load recent messages from a conversation, ordered by creation time."""
    msgs_ref = convo_ref.collection("messages").order_by("created_at").limit(limit)
    return [doc.to_dict() async for doc in msgs_ref.stream()]
