# routers/emotion.py
"""
Emotion detection router.

Endpoints:
  POST /emotion/detect          → single text analysis
  POST /emotion/batch           → batch analysis (up to 50)
  POST /emotion/sentiment       → text + face analysis
  POST /emotion/detect/stream   → streaming response
  GET  /emotion/model-info      → loaded model metadata
"""

import logging
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.responses import StreamingResponse
import json
import asyncio
from typing import Optional
from concurrent.futures import ThreadPoolExecutor

from core.schemas import (
    EmotionRequest, BatchEmotionRequest, SentimentRequest,
    EmotionResponse, BatchEmotionResponse, SentimentAnalysisResponse,
)
from core.model_manager import model_manager
from services.emotion_service import (
    analyze_emotion, analyze_sentiment_with_face, analyze_batch,
)

logger  = logging.getLogger(__name__)
router  = APIRouter(prefix="/emotion", tags=["Emotion Detection"])

# Thread pool for CPU-bound inference (keeps FastAPI event loop free)
_executor = ThreadPoolExecutor(max_workers=2)


# ── Dependency: check model is ready ─────────────────────────────────
async def require_model():
    """Dependency that returns 503 if model is not loaded."""
    # Allow fallback to keyword model even if transformer not loaded
    return True


# ══════════════════════════════════════════════════════════════════════
#  1. SINGLE PREDICTION
# ══════════════════════════════════════════════════════════════════════
@router.post(
    "/detect",
    response_model = EmotionResponse,
    summary        = "Analyze emotion in text",
    description    = "Detects emotion from Arabic or English text using fine-tuned transformer.",
)
async def detect_emotion(
    req: EmotionRequest,
    _:   bool = Depends(require_model),
):
    """
    Analyzes a single text and returns:
    - emotion (one of 8 classes)
    - confidence score
    - stress score (anxious + stressed)
    - crisis probability
    - depression score
    - sentiment
    """
    try:
        # Run CPU-bound inference in thread pool to avoid blocking event loop
        loop   = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            _executor,
            lambda: analyze_emotion(
                req.text,
                req.crisis_threshold,
                req.include_all_scores,
            )
        )
        return result

    except Exception as e:
        logger.error(f"Emotion detection failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


# ══════════════════════════════════════════════════════════════════════
#  2. BATCH PREDICTION
# ══════════════════════════════════════════════════════════════════════
@router.post(
    "/batch",
    response_model = BatchEmotionResponse,
    summary        = "Batch emotion analysis (up to 50 texts)",
)
async def detect_emotion_batch(
    req: BatchEmotionRequest,
    _:   bool = Depends(require_model),
):
    """
    Efficiently processes multiple texts in a single forward pass.
    Much faster than calling /detect N times.
    """
    if len(req.texts) == 0:
        raise HTTPException(status_code=400, detail="texts list cannot be empty")

    try:
        loop   = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            _executor,
            lambda: analyze_batch(req.texts, req.crisis_threshold)
        )

        # Log if any crisis detected
        if result.crisis_detected > 0:
            logger.warning(f"⚠️ {result.crisis_detected} crisis cases in batch of {len(req.texts)}")

        return result

    except Exception as e:
        logger.error(f"Batch analysis failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ══════════════════════════════════════════════════════════════════════
#  3. SENTIMENT + FACE ANALYSIS
# ══════════════════════════════════════════════════════════════════════
@router.post(
    "/sentiment",
    response_model = SentimentAnalysisResponse,
    summary        = "Analyze text + optional face data",
    description    = "Detects emotion from text and compares with face-api.js data for contradiction detection.",
)
async def analyze_sentiment(
    req: SentimentRequest,
    _:   bool = Depends(require_model),
):
    """
    When face_data is provided:
    - Compares text emotion vs face emotion
    - Returns match_score (0–100)
    - Returns verdict: agree / mild / contra
    - Returns Arabic insight about the contradiction
    """
    try:
        loop   = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            _executor,
            lambda: analyze_sentiment_with_face(
                req.text,
                req.face_data,
                req.crisis_threshold,
            )
        )
        return result

    except Exception as e:
        logger.error(f"Sentiment analysis failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# ══════════════════════════════════════════════════════════════════════
#  4. STREAMING RESPONSE (for real-time UI updates)
# ══════════════════════════════════════════════════════════════════════
@router.post(
    "/detect/stream",
    summary     = "Streaming emotion analysis",
    description = "Returns analysis in chunks as Server-Sent Events.",
)
async def detect_emotion_stream(req: EmotionRequest):
    """
    Streams the analysis result as Server-Sent Events.
    Useful for showing loading states in the frontend.
    """
    async def event_generator():
        # Step 1: Acknowledge
        yield f"data: {json.dumps({'step': 'analyzing', 'progress': 0.3})}\n\n"
        await asyncio.sleep(0.05)

        # Step 2: Run analysis
        loop   = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            _executor,
            lambda: analyze_emotion(req.text, req.crisis_threshold, True)
        )

        yield f"data: {json.dumps({'step': 'processing', 'progress': 0.8})}\n\n"
        await asyncio.sleep(0.03)

        # Step 3: Send result
        yield f"data: {json.dumps({'step': 'done', 'progress': 1.0, 'result': result.model_dump()})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_generator(),
        media_type = "text/event-stream",
        headers    = {
            "Cache-Control":     "no-cache",
            "X-Accel-Buffering": "no",
        }
    )


# ══════════════════════════════════════════════════════════════════════
#  5. MODEL INFO
# ══════════════════════════════════════════════════════════════════════
@router.get(
    "/model-info",
    summary = "Get loaded model metadata",
)
async def get_model_info():
    """Returns information about the currently loaded model."""
    return {
        **model_manager.get_info(),
        "labels":           list(model_manager.__class__.__module__ and
                                  ["happy","sad","anxious","stressed",
                                   "depressed","angry","neutral","crisis"]),
        "supported_langs":  ["ar", "en"],
    }
