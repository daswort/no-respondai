"""Firestore client singleton."""

import os

from google.cloud import firestore

from app.config import settings

_client: firestore.AsyncClient | None = None


def get_db() -> firestore.AsyncClient:
    """Returns a singleton async Firestore client.

    If firestore_emulator_host is set, routes all traffic to the local emulator.
    """
    global _client
    if _client is None:
        # The Firestore SDK checks os.environ for this variable,
        # but pydantic-settings reads .env without exporting to os.environ.
        # So we bridge them here.
        if settings.firestore_emulator_host:
            os.environ["FIRESTORE_EMULATOR_HOST"] = settings.firestore_emulator_host

        _client = firestore.AsyncClient(
            project=settings.gcp_project_id or "demo-local",
            database=settings.firestore_database,
        )
    return _client
