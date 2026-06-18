# services/emotion_service.py
"""
Emotion service — business logic between router and model manager.

Responsibilities:
  - Input validation and sanitization
  - Calling the model manager
  - Post-processing results
  - Face+text contradiction analysis
  - Formatting final response
"""

import re
import logging
import time
from typing import Optional
from core.model_manager import model_manager, LABELS, LABEL_NAMES, VALENCE
from core.schemas import (
    EmotionResponse, SentimentAnalysisResponse, BatchEmotionResponse,
    EmotionLabel, SentimentLabel,
)

logger = logging.getLogger(__name__)


# ── Text sanitizer ────────────────────────────────────────────────────
def sanitize_text(text: str) -> str:
    """Clean text before inference."""
    text = text.strip()
    # Collapse whitespace
    text = re.sub(r'\s+', ' ', text)
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', ' ', text)
    # Remove URLs
    text = re.sub(r'https?://\S+|www\.\S+', ' ', text)
    return text.strip()


# ── Face data helpers ─────────────────────────────────────────────────
FACE_VALENCE_MAP = {
    "happy":    "positive",
    "sad":      "negative",
    "angry":    "negative",
    "fearful":  "negative",
    "disgusted":"negative",
    "surprised":"neutral",
    "neutral":  "neutral",
}

def _get_dominant_face(face_data: dict) -> tuple[str, float]:
    """Returns (dominant_emotion, score) from face-api.js data."""
    if not face_data:
        return "neutral", 0.0
    dominant = max(face_data, key=face_data.get)
    return dominant, float(face_data[dominant])

# Emotion similarity matrix — scores reflect cross-modal alignment (0-100).
# Built from clinical co-occurrence patterns and valence/arousal proximity.
_EMOTION_SIMILARITY: dict[str, dict[str, float]] = {
    "happy":     {"happy": 100, "joy": 95,    "neutral": 50, "surprised": 40,
                  "sad": 5,    "anxious": 10,  "angry": 8,   "depressed": 5},
    "sad":       {"sad": 100,  "depressed": 88,"grief": 85,  "anxious": 40,
                  "neutral": 22,"angry": 30,   "stressed": 35,"happy": 5},
    "depressed": {"depressed": 100,"sad": 88, "grief": 80,   "anxious": 45,
                  "stressed": 50, "neutral": 18,"angry": 28, "happy": 5},
    "anxious":   {"anxious": 100,"stressed": 85,"fear": 90,  "sad": 40,
                  "depressed": 45,"angry": 42, "neutral": 22,"happy": 8},
    "stressed":  {"stressed": 100,"anxious": 85,"angry": 60, "fear": 68,
                  "sad": 45,   "depressed": 50,"neutral": 25,"happy": 10},
    "angry":     {"angry": 100, "stressed": 60,"anxious": 42,"sad": 30,
                  "disgusted": 72,"neutral": 20,"happy": 8,  "depressed": 28},
    "neutral":   {"neutral": 100,"happy": 50, "stressed": 30,"sad": 25,
                  "anxious": 28, "angry": 20, "depressed": 18},
    "fear":      {"fear": 100,  "anxious": 90,"stressed": 72,"sad": 38,
                  "angry": 35,  "neutral": 20,"happy": 5,   "depressed": 40},
    "disgusted": {"disgusted": 100,"angry": 72,"stressed": 45,"neutral": 25,
                  "sad": 30,    "anxious": 35,"happy": 5},
    "surprised": {"surprised": 100,"neutral": 45,"happy": 40,"anxious": 35,
                  "fear": 30,   "angry": 20,  "sad": 15},
    "crisis":    {"crisis": 100, "depressed": 70,"sad": 60,  "anxious": 55,
                  "fear": 50,   "angry": 45,  "neutral": 10,"happy": 2},
}


def _compute_match_score(text_emotion: str, face_emotion: str) -> int:
    """
    Compute 0–100 match score between text and face emotions.
    Uses a pre-defined similarity matrix for nuanced cross-modal scoring.
    Falls back to valence-based heuristic for unknown emotion pairs.
    """
    te = text_emotion.lower()
    fe = face_emotion.lower()

    if te == fe:
        return 100

    # Direct matrix lookup
    row = _EMOTION_SIMILARITY.get(te, {})
    score = row.get(fe)
    if score is not None:
        return int(score)

    # Reverse lookup (similarity is approximately symmetric)
    row_rev = _EMOTION_SIMILARITY.get(fe, {})
    score_rev = row_rev.get(te)
    if score_rev is not None:
        return int(score_rev * 0.9)

    # Valence-based fallback for truly unknown pairs
    TEXT_VALENCE = {k: ("positive" if v > 0.2 else ("negative" if v < -0.2 else "neutral"))
                    for k, v in VALENCE.items()}
    FACE_VALENCE = FACE_VALENCE_MAP
    tv = TEXT_VALENCE.get(te, "neutral")
    fv = FACE_VALENCE.get(fe, "neutral")
    if tv == fv:          return 65
    if "neutral" in (tv, fv): return 40
    return 15  # opposite valence

def _build_insight(text_emotion: str, face_emotion: str,
                   verdict: str, lang: str = "ar") -> str:
    """Generate Arabic insight about the text/face comparison."""
    if verdict == "agree":
        return f"النص والوجه متسقان — كلاهما يُظهر {_ar_emotion(text_emotion)}."
    if verdict == "mild":
        return (f"تناقض طفيف: النص يعبّر عن {_ar_emotion(text_emotion)} "
                f"بينما الوجه يُظهر {_ar_emotion(face_emotion)}.")
    return (f"⚠️ تناقض واضح: تكتب عن {_ar_emotion(text_emotion)} "
            f"لكن وجهك يُظهر {_ar_emotion(face_emotion)}. "
            f"قد تكون تُخفي مشاعرك الحقيقية.")

AR_EMOTIONS = {
    "happy": "السعادة", "sad": "الحزن", "anxious": "القلق",
    "stressed": "التوتر", "depressed": "الاكتئاب", "angry": "الغضب",
    "neutral": "الهدوء", "crisis": "أزمة نفسية",
}
def _ar_emotion(e: str) -> str:
    return AR_EMOTIONS.get(e, e)


# ══════════════════════════════════════════════════════════════════════
#  SERVICE FUNCTIONS
# ══════════════════════════════════════════════════════════════════════
def analyze_emotion(
    text:             str,
    crisis_threshold: Optional[float] = None,
    include_all:      bool            = True,
) -> EmotionResponse:
    """
    Analyze a single text and return EmotionResponse.
    Falls back gracefully if model is not loaded.
    """
    text = sanitize_text(text)

    if not model_manager.is_ready:
        # Graceful fallback — basic keyword check
        logger.warning("Model not ready — using keyword fallback")
        from models.emotion_model import detect_emotion
        result = detect_emotion(text)
        return EmotionResponse(
            emotion            = EmotionLabel(result.dominant_emotion),
            confidence         = result.confidence_score,
            stress_score       = result.all_scores.get("stressed", 0) + result.all_scores.get("anxious", 0),
            crisis_probability = result.all_scores.get("crisis", 0),
            depression_score   = result.all_scores.get("depressed", 0) + result.all_scores.get("sad", 0),
            sentiment          = SentimentLabel(result.sentiment),
            sentiment_score    = result.sentiment_score,
            all_scores         = result.all_scores if include_all else None,
            crisis_flag        = result.dominant_emotion == "crisis",
            language_detected  = "ar" if bool(re.search(r'[\u0600-\u06ff]', text)) else "en",
            model_version      = "keyword_fallback",
            inference_ms       = 0.0,
        )

    result = model_manager.predict_single(text, crisis_threshold)

    return EmotionResponse(
        emotion            = EmotionLabel(result["emotion"]),
        confidence         = result["confidence"],
        stress_score       = result["stress_score"],
        crisis_probability = result["crisis_probability"],
        depression_score   = result["depression_score"],
        sentiment          = SentimentLabel(result["sentiment"]),
        sentiment_score    = result["sentiment_score"],
        all_scores         = result["all_scores"] if include_all else None,
        crisis_flag        = result["crisis_flag"],
        language_detected  = result["language_detected"],
        model_version      = result["model_version"],
        inference_ms       = result["inference_ms"],
    )


def analyze_sentiment_with_face(
    text:             str,
    face_data:        Optional[dict]  = None,
    crisis_threshold: Optional[float] = None,
) -> SentimentAnalysisResponse:
    """
    Analyze text + optional face data.
    Returns extended response with contradiction detection.
    """
    # Get text emotion
    base = analyze_emotion(text, crisis_threshold, include_all=True)

    if not face_data:
        return SentimentAnalysisResponse(
            **base.model_dump(),
            has_face_data          = False,
            face_dominant_emotion  = None,
            contradiction_detected = False,
            match_score            = 75,
            verdict                = "agree",
            insight                = f"النص يُظهر {_ar_emotion(base.emotion)} "
                                     f"بثقة {base.confidence:.0%}. (لا توجد بيانات الكاميرا)",
        )

    face_dominant, face_score = _get_dominant_face(face_data)
    match    = _compute_match_score(str(base.emotion), face_dominant)
    verdict  = "agree" if match >= 70 else ("mild" if match >= 40 else "contra")
    insight  = _build_insight(str(base.emotion), face_dominant, verdict)

    return SentimentAnalysisResponse(
        **base.model_dump(),
        has_face_data          = True,
        face_dominant_emotion  = face_dominant,
        contradiction_detected = verdict == "contra",
        match_score            = match,
        verdict                = verdict,
        insight                = insight,
    )


def analyze_batch(
    texts:            list[str],
    crisis_threshold: Optional[float] = None,
) -> BatchEmotionResponse:
    """Efficient batch analysis."""
    t0           = time.time()
    clean_texts  = [sanitize_text(t) for t in texts]

    if model_manager.is_ready:
        raw_results = model_manager.predict_batch(clean_texts, crisis_threshold)
    else:
        raw_results = [model_manager.predict_single(t, crisis_threshold)
                       for t in clean_texts]

    responses = []
    crisis_count = 0
    for r in raw_results:
        if r["crisis_flag"]:
            crisis_count += 1
        responses.append(EmotionResponse(
            emotion            = EmotionLabel(r["emotion"]),
            confidence         = r["confidence"],
            stress_score       = r["stress_score"],
            crisis_probability = r["crisis_probability"],
            depression_score   = r["depression_score"],
            sentiment          = SentimentLabel(r["sentiment"]),
            sentiment_score    = r["sentiment_score"],
            all_scores         = r["all_scores"],
            crisis_flag        = r["crisis_flag"],
            language_detected  = r["language_detected"],
            model_version      = r["model_version"],
            inference_ms       = r["inference_ms"],
        ))

    return BatchEmotionResponse(
        results         = responses,
        total           = len(responses),
        crisis_detected = crisis_count,
        processing_ms   = round((time.time() - t0) * 1000, 2),
    )
