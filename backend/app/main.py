"""No-RespondAI — FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, conversations, data_sources, products, webhook
from app.api import settings as settings_api
from app.config import settings
from app.core.logging import setup_logging

# Configure structured logging before anything else
setup_logging(debug=settings.debug)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.2.0",
    description="AI sales agent for WhatsApp — SaaS multi-tenant",
    lifespan=lifespan,
)

# CORS — allow Flutter web/mobile
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes — webhook stays at root, everything else under /api
app.include_router(webhook.router, tags=["WhatsApp Webhook"])
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(conversations.router, prefix="/api/conversations", tags=["Conversations"])
app.include_router(products.router, prefix="/api/products", tags=["Products"])
app.include_router(settings_api.router, prefix="/api/settings", tags=["Settings"])
app.include_router(data_sources.router, prefix="/api/data-sources", tags=["Data Sources"])


@app.get("/health")
async def health():
    return {"status": "ok", "service": settings.app_name}
