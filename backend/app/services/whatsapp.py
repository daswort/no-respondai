"""WhatsApp Cloud API client — send messages and manage conversations."""

import logging

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class WhatsAppClient:
    """Client for the WhatsApp Business Cloud API."""

    def __init__(self, phone_number_id: str, access_token: str):
        self.phone_number_id = phone_number_id
        self.access_token = access_token
        self.base_url = (
            f"{settings.wa_api_base_url}/{settings.wa_api_version}/{phone_number_id}"
        )
        self.headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }

    async def send_text_message(self, to: str, text: str) -> dict:
        """
        Send a text message via WhatsApp.

        Args:
            to: Recipient phone number (with country code, e.g. '5491155551234')
            text: Message text

        Returns:
            WhatsApp API response dict
        """
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {"preview_url": False, "body": text},
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.base_url}/messages",
                headers=self.headers,
                json=payload,
            )

            if response.status_code != 200:
                logger.error(
                    "WhatsApp API error: %s %s", response.status_code, response.text
                )
                response.raise_for_status()

            data = response.json()
            logger.info("Message sent to %s, id: %s", to, data.get("messages", [{}])[0].get("id"))
            return data

    async def mark_as_read(self, message_id: str) -> None:
        """Mark a message as read (blue ticks)."""
        payload = {
            "messaging_product": "whatsapp",
            "status": "read",
            "message_id": message_id,
        }

        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(
                f"{self.base_url}/messages",
                headers=self.headers,
                json=payload,
            )


def parse_webhook_message(payload: dict) -> dict | None:
    """
    Parse an incoming WhatsApp webhook payload.

    Returns a dict with: sender_wa_id, sender_name, message_id, text, phone_number_id
    Or None if the payload is not a text message.
    """
    try:
        entry = payload.get("entry", [])
        if not entry:
            return None

        changes = entry[0].get("changes", [])
        if not changes:
            return None

        value = changes[0].get("value", {})

        # Only process messages, not status updates
        messages = value.get("messages", [])
        if not messages:
            return None

        message = messages[0]

        # Only handle text messages for MVP
        if message.get("type") != "text":
            logger.info("Ignoring non-text message type: %s", message.get("type"))
            return None

        contacts = value.get("contacts", [{}])
        metadata = value.get("metadata", {})

        return {
            "sender_wa_id": message["from"],
            "sender_name": contacts[0].get("profile", {}).get("name", ""),
            "message_id": message["id"],
            "text": message["text"]["body"],
            "phone_number_id": metadata.get("phone_number_id", ""),
            "timestamp": message.get("timestamp", ""),
        }
    except (KeyError, IndexError) as e:
        logger.warning("Failed to parse webhook payload: %s", e)
        return None
