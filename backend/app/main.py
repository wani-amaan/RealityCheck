"""RealityCheck FastAPI application entry point."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.models  # noqa: F401  Ensure SQLAlchemy models are registered before init_db
from app.core.config import get_settings
from app.db.database import init_db
from app.routers import auth, health, investigations, search

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize SQLite tables on application startup."""
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-assisted factual claim investigation backend API.",
    lifespan=lifespan,
)

raw_frontend_origins = [
    item.strip().rstrip("/")
    for item in (settings.frontend_url or "").split(",")
    if item.strip()
]

allowed_origins = [
    origin.strip()
    for origin in [
        *raw_frontend_origins,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    if origin and origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(dict.fromkeys(allowed_origins)),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(investigations.router)
app.include_router(search.router)


@app.get("/", tags=["Root"])
def read_root() -> dict[str, str]:
    """Root endpoint confirming API availability."""
    return {
        "name": "RealityCheck",
        "tagline": "Don't Just Believe. Investigate.",
        "health": "/api/health",
    }
