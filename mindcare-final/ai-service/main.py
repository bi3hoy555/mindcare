# ai-service/main.py
"""
Mental Health AI Service — v2.0
FastAPI app with transformer-based emotion detection.

Architecture:
  main.py          ← App factory + lifespan
  core/
    model_manager  ← Singleton model loader (load once, serve forever)
    schemas        ← All Pydantic types
    config         ← Settings from .env
  routers/
    emotion        ← POST /emotion/detect, /batch, /sentiment
    chat           ← POST /chat
    health         ← GET  /health
  services/
    emotion_service ← Business logic + face contradiction
    chat_service    ← Anthropic chat
"""

import os
import sys
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from dotenv import load_dotenv

# ── Load env ──────────────────────────────────────────────────────────
load_dotenv()
sys.path.insert(0, str(Path(__file__).parent))

from core.model_manager import model_manager
from routers import emotion as emotion_router
from routers import chat as chat_router
from routers import health as health_router
from routers import recommendations as recommendations_router
from routers import media_recommendations as media_recs_router
from routers import addiction as addiction_router

logging.basicConfig(
    level  = logging.INFO,
    format = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════════
#  LIFESPAN — model loads ONCE on startup
# ══════════════════════════════════════════════════════════════════════
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup: load transformer model into GPU memory.
    Shutdown: clean up resources.
    """
    t0 = time.time()
    logger.info("=" * 56)
    logger.info("  Mental Health AI Service v2.0 — Starting up")
    logger.info("=" * 56)

    # ── Find best available model path ───────────────────────────
    base_dir = Path(__file__).resolve().parent
    model_path = os.getenv("MODEL_PATH", "")
    candidate_paths = []
    for p in [model_path,
              "transformer_training/checkpoints/best_model",
              "transformer_training/checkpoints/camelbert_run1/best_model",
              "transformer_training/checkpoints/xlm_run1/best_model"]:
        if not p:
            continue
        path = Path(p)
        if not path.is_absolute():
            path = base_dir / path
        candidate_paths.append(path)

    logger.info("Looking for emotion model in the following locations:")
    for path in candidate_paths:
        logger.info(f"  - {path}")

    resolved_path = None
    for path in candidate_paths:
        if path.exists():
            resolved_path = path
            break

    if resolved_path:
        crisis_thr = float(os.getenv("CRISIS_THRESHOLD", "0.35"))
        compile_m  = os.getenv("COMPILE_MODEL", "true").lower() == "true"
        ok = model_manager.load(
            model_path       = resolved_path,
            crisis_threshold = crisis_thr,
            compile_model    = compile_m,
        )
        if ok:
            logger.info(f"  ✅ Transformer model loaded: {resolved_path}")
            logger.info(f"  ✅ Crisis threshold: {crisis_thr}")
        else:
            logger.warning("  ⚠️  Model load failed — using keyword fallback")
    else:
        logger.warning("  ⚠️  No trained model found — using keyword fallback")
        logger.warning("  Run training first: python transformer_training/train.py")

    elapsed = time.time() - t0
    logger.info(f"  Startup complete in {elapsed:.2f}s")
    logger.info(f"  Docs: http://localhost:{os.getenv('PORT', 8000)}/docs")
    logger.info("=" * 56)

    yield  # ← app runs here

    # ── Shutdown ─────────────────────────────────────────────────
    logger.info("Shutting down AI service...")
    import torch
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    logger.info("Shutdown complete.")


# ══════════════════════════════════════════════════════════════════════
#  APP FACTORY
# ══════════════════════════════════════════════════════════════════════
def create_app() -> FastAPI:
    app = FastAPI(
        title       = "🧠 Mental Health AI Service",
        description = """
## Mental Health AI Platform — v2.0

Transformer-based NLP service for mental health analysis.

### Features
- **Emotion Detection** — 8 classes: happy, sad, anxious, stressed, depressed, angry, neutral, crisis
- **Arabic-first** — fine-tuned on CAMeLBERT / XLM-RoBERTa
- **Crisis Detection** — tunable threshold, keyword pre-screening
- **Face + Text Analysis** — contradiction detection
- **Batch Processing** — up to 50 texts per request
- **Streaming** — SSE for real-time UI updates
- **Chat** — Arabic mental health support via Claude

### Accuracy
| Model | Accuracy | Macro F1 |
|-------|----------|----------|
| CAMeLBERT | 86–90% | 83–88% |
| XLM-RoBERTa | 88–92% | 85–90% |
| Ensemble | 90–94% | 87–92% |
        """,
        version     = "2.0.0",
        lifespan    = lifespan,
        docs_url    = "/docs",
        redoc_url   = "/redoc",
    )

    # ── Middleware ────────────────────────────────────────────────
    allowed_origins = os.getenv("ALLOWED_ORIGINS", "*").split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins      = allowed_origins,
        allow_credentials  = True,
        allow_methods      = ["*"],
        allow_headers      = ["*"],
    )
    app.add_middleware(GZipMiddleware, minimum_size=500)

    # ── Request timing middleware ─────────────────────────────────
    @app.middleware("http")
    async def add_timing_header(request: Request, call_next):
        t0       = time.time()
        response = await call_next(request)
        elapsed  = round((time.time() - t0) * 1000, 1)
        response.headers["X-Process-Time-Ms"] = str(elapsed)
        return response

    # ── Global exception handler ──────────────────────────────────
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled error on {request.url}: {exc}", exc_info=True)
        return JSONResponse(
            status_code = 500,
            content     = {"error": "Internal server error", "detail": str(exc)},
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        return JSONResponse(
            status_code = exc.status_code,
            content     = {"error": exc.detail},
        )

    # ── Routers ───────────────────────────────────────────────────
    app.include_router(health_router.router)
    app.include_router(emotion_router.router,        prefix="/api/v1")
    app.include_router(chat_router.router,           prefix="/api/v1")
    app.include_router(recommendations_router.router,prefix="/api/v1")
    app.include_router(media_recs_router.router,     prefix="/api/v1")   # Task 1
    app.include_router(addiction_router.router,      prefix="/api/v1")   # Task 3

    return app


# ── Create app instance ───────────────────────────────────────────────
app = create_app()


# ══════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host        = "0.0.0.0",
        port        = int(os.getenv("PORT", 8000)),
        reload      = os.getenv("DEBUG", "false").lower() == "true",
        workers     = 1,   # single worker to share GPU model in memory
        log_level   = "info",
        access_log  = True,
    )
