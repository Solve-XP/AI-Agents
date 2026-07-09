"""GET /health — liveness/readiness check for the API, database, and Ollama."""
from __future__ import annotations

import logging

import httpx
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db

logger = logging.getLogger(__name__)
router = APIRouter(tags=["health"])


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    status = {"api": "ok", "database": "unknown", "ollama": "unknown"}

    try:
        db.execute(text("SELECT 1"))
        status["database"] = "ok"
    except Exception as exc:  # noqa: BLE001
        status["database"] = f"error: {exc}"

    try:
        resp = httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=3.0)
        status["ollama"] = "ok" if resp.status_code == 200 else f"error: HTTP {resp.status_code}"
    except Exception as exc:  # noqa: BLE001
        status["ollama"] = f"error: {exc}"

    overall = "healthy" if status["database"] == "ok" and status["ollama"] == "ok" else "degraded"
    return {"status": overall, "components": status}
