"""Authentication endpoints — register, login, and onboarding."""

import logging
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, EmailStr

from app.core.security import create_access_token, hash_password, verify_password
from app.db import get_db

router = APIRouter()
logger = logging.getLogger(__name__)


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    business_name: str


class LoginRequest(BaseModel):
    email: str
    password: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    business_id: str
    business_name: str


@router.post("/register", response_model=AuthResponse)
async def register(req: RegisterRequest):
    """Create a new business account."""
    db = get_db()

    # Check if email already exists
    existing = (
        db.collection("businesses")
        .where("owner_email", "==", req.email)
        .limit(1)
    )
    docs = [doc async for doc in existing.stream()]
    if docs:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una cuenta con ese email",
        )

    # Create business document
    now = datetime.now(UTC)
    business_data = {
        "name": req.business_name,
        "owner_email": req.email,
        "hashed_password": hash_password(req.password),
        "tone": "friendly",
        "agent_active": False,  # starts paused until WhatsApp is configured
        "custom_rules": "",
        "wa_phone_number_id": "",
        "wa_access_token": "",
        "created_at": now,
    }

    doc_ref = db.collection("businesses").document()
    await doc_ref.set(business_data)

    token = create_access_token({"sub": doc_ref.id, "email": req.email})

    return AuthResponse(
        access_token=token,
        business_id=doc_ref.id,
        business_name=req.business_name,
    )


@router.post("/login", response_model=AuthResponse)
async def login(req: LoginRequest):
    """Login and receive a JWT token."""
    db = get_db()

    query = (
        db.collection("businesses")
        .where("owner_email", "==", req.email)
        .limit(1)
    )
    docs = [doc async for doc in query.stream()]

    if not docs:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email o contraseña incorrectos",
        )

    doc = docs[0]
    business = doc.to_dict()

    if not verify_password(req.password, business["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email o contraseña incorrectos",
        )

    token = create_access_token({"sub": doc.id, "email": req.email})

    return AuthResponse(
        access_token=token,
        business_id=doc.id,
        business_name=business["name"],
    )


# ─── Onboarding ──────────────────────────────────────────────────────────────


class OnboardingRequest(BaseModel):
    """Full self-service onboarding: creates account + configures WhatsApp."""

    email: EmailStr
    password: str
    business_name: str
    tone: str = "friendly"
    custom_rules: str = ""
    # WhatsApp (optional at onboarding, can be set later in /settings)
    wa_phone_number_id: str = ""
    wa_access_token: str = ""
    # Legacy: direct spreadsheet
    spreadsheet_id: str = ""


@router.post("/onboarding", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def onboarding(req: OnboardingRequest):
    """Self-service onboarding — register + full initial configuration.

    Creates the business document with all settings ready so the agent
    can start responding immediately after WhatsApp is connected.
    """
    db = get_db()

    # Check if email already exists
    existing = (
        db.collection("businesses")
        .where("owner_email", "==", req.email)
        .limit(1)
    )
    docs = [doc async for doc in existing.stream()]
    if docs:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una cuenta con ese email",
        )

    now = datetime.now(UTC)
    business_data = {
        "name": req.business_name,
        "owner_email": req.email,
        "hashed_password": hash_password(req.password),
        "tone": req.tone,
        "agent_active": bool(req.wa_phone_number_id),  # auto-activate if WA is set
        "custom_rules": req.custom_rules,
        "wa_phone_number_id": req.wa_phone_number_id,
        "wa_access_token": req.wa_access_token,
        "spreadsheet_id": req.spreadsheet_id,
        "created_at": now,
    }

    doc_ref = db.collection("businesses").document()
    await doc_ref.set(business_data)

    logger.info("Onboarded business '%s' (id=%s)", req.business_name, doc_ref.id)

    token = create_access_token({"sub": doc_ref.id, "email": req.email})

    return AuthResponse(
        access_token=token,
        business_id=doc_ref.id,
        business_name=req.business_name,
    )

