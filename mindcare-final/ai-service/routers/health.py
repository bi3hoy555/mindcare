# routers/health.py
"""Health check router."""

import time
from fastapi import APIRouter
from core.model_manager import model_manager
from core.schemas import HealthResponse
from datetime import datetime, timezone

router = APIRouter(tags=["Health"])
_start = time.time()


@router.get("/health", response_model=HealthResponse, summary="Service health check")
async def health():
    """
    Returns service status including:
    - Model load status
    - Model accuracy (if available)
    - Device (GPU/CPU)
    - Uptime
    """
    info = model_manager.get_info()
    return HealthResponse(
        status         = "ok" if info["ready"] else "degraded",
        model          = info["version"],
        model_accuracy = info.get("accuracy"),
        device         = info["device"],
        uptime_s       = round(time.time() - _start, 1),
        timestamp      = datetime.now(timezone.utc).isoformat(),
    )


@router.get("/", include_in_schema=False)
async def root():
    return {"service": "Mental Health AI", "version": "2.0.0", "docs": "/docs"}
