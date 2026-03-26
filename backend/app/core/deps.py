"""FastAPI dependency injection — current user, DB client, etc."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import decode_access_token
from app.db import get_db

security_scheme = HTTPBearer()


async def get_current_business(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
):
    """Extract business_id from JWT token. Returns the business document dict."""
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
        )

    business_id = payload.get("sub")
    if not business_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
        )

    db = get_db()
    doc = await db.collection("businesses").document(business_id).get()
    if not doc.exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Negocio no encontrado",
        )

    return {"id": doc.id, **doc.to_dict()}


async def get_business_id(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
) -> str:
    """Extract only the business_id from the JWT — no Firestore lookup.

    Use when the route only needs tenant isolation (e.g. ingestion, data queries)
    but doesn't need the full business document.
    """
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
        )

    business_id = payload.get("sub")
    if not business_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token sin business_id",
        )

    return business_id
