"""WhatsApp webhook endpoints — verification and incoming message handling."""

import asyncio
import logging

from fastapi import APIRouter, Query, Request, Response

from app.config import settings
from app.db import get_db
from app.services.agent import process_incoming_message
from app.services.whatsapp import parse_webhook_message

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
):
    """
    Meta sends a GET request to verify the webhook URL.
    We must respond with the challenge if the verify_token matches.
    """
    if hub_mode == "subscribe" and hub_verify_token == settings.wa_verify_token:
        logger.info("Webhook verified successfully")
        return Response(content=hub_challenge, media_type="text/plain")

    logger.warning("Webhook verification failed: mode=%s", hub_mode)
    return Response(content="Verification failed", status_code=403)


@router.post("/webhook")
async def receive_webhook(request: Request):
    """
    Meta sends incoming messages via POST.
    We parse the payload, find the business, and trigger the agent pipeline.
    """
    payload = await request.json()
    logger.debug("Webhook payload: %s", payload)

    # Parse the message
    parsed = parse_webhook_message(payload)
    if parsed is None:
        # Not a text message or status update — acknowledge anyway
        return {"status": "ok"}

    logger.info(
        "Incoming message from %s (%s): %s",
        parsed["sender_name"],
        parsed["sender_wa_id"],
        parsed["text"][:50],
    )

    # Find the business by phone_number_id
    db = get_db()
    business_id = await _find_business_by_phone_number_id(db, parsed["phone_number_id"])

    if not business_id:
        logger.error("No business found for phone_number_id %s", parsed["phone_number_id"])
        return {"status": "ok"}

    # Fire and forget — don't block the webhook response
    asyncio.create_task(
        process_incoming_message(
            business_id=business_id,
            sender_wa_id=parsed["sender_wa_id"],
            sender_name=parsed["sender_name"],
            message_text=parsed["text"],
            wa_message_id=parsed["message_id"],
        )
    )

    return {"status": "ok"}


async def _find_business_by_phone_number_id(db, phone_number_id: str) -> str | None:
    """Find business document ID by WhatsApp phone_number_id."""
    query = (
        db.collection("businesses")
        .where("wa_phone_number_id", "==", phone_number_id)
        .limit(1)
    )
    docs = [doc async for doc in query.stream()]
    if docs:
        return docs[0].id
    return None
