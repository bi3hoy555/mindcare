# core/schemas.py
"""
All Pydantic schemas for request validation and response serialization.
Single source of truth for API contracts.
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional
from enum import Enum


# ── Enums ──────────────────────────────────────────────────────────────
class EmotionLabel(str, Enum):
    happy     = "happy"
    sad       = "sad"
    anxious   = "anxious"
    stressed  = "stressed"
    depressed = "depressed"
    angry     = "angry"
    neutral   = "neutral"
    crisis    = "crisis"

class SentimentLabel(str, Enum):
    positive = "positive"
    negative = "negative"
    neutral  = "neutral"


# ══════════════════════════════════════════════════════════════════════
#  REQUESTS
# ══════════════════════════════════════════════════════════════════════
class EmotionRequest(BaseModel):
    text: str = Field(
        ...,
        min_length = 1,
        max_length = 2000,
        description = "Text to analyze (Arabic or English)",
        examples   = ["أنا حزين جداً اليوم", "I'm feeling very anxious about work"]
    )
    include_all_scores: bool = Field(
        default = True,
        description = "Whether to include scores for all emotion classes"
    )
    crisis_threshold: Optional[float] = Field(
        default  = None,
        ge       = 0.0,
        le       = 1.0,
        description = "Override default crisis detection threshold (0.35)"
    )

    @field_validator('text')
    @classmethod
    def clean_text(cls, v: str) -> str:
        return v.strip()


class SentimentRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    face_data: Optional[dict] = Field(
        default     = None,
        description = "face-api.js expression scores {happy:0.8, sad:0.1, ...}"
    )
    crisis_threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class BatchEmotionRequest(BaseModel):
    texts: list[str] = Field(
        ...,
        min_length  = 1,
        max_length  = 50,
        description = "List of texts (max 50 per batch)"
    )
    crisis_threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    history: list[dict] = Field(
        default     = [],
        max_length  = 20,
        description = "Previous messages [{role, content}]"
    )


# ══════════════════════════════════════════════════════════════════════
#  RESPONSES
# ══════════════════════════════════════════════════════════════════════
class EmotionResponse(BaseModel):
    """Full emotion analysis result."""

    # Primary output
    emotion:     EmotionLabel = Field(..., description="Dominant emotion class")
    confidence:  float        = Field(..., ge=0.0, le=1.0, description="Model confidence 0–1")

    # Specialized scores (most useful for mental health)
    stress_score:       float = Field(..., ge=0.0, le=1.0,
                                      description="Combined stress+anxiety score")
    crisis_probability: float = Field(..., ge=0.0, le=1.0,
                                      description="Probability of crisis/suicidal ideation")
    depression_score:   float = Field(..., ge=0.0, le=1.0,
                                      description="Combined depressed+sad score")

    # Sentiment
    sentiment:       SentimentLabel = Field(..., description="Overall sentiment")
    sentiment_score: float          = Field(..., ge=-1.0, le=1.0,
                                            description="Sentiment score −1 (neg) to +1 (pos)")

    # All scores (optional)
    all_scores: Optional[dict[str, float]] = Field(
        default     = None,
        description = "Probability for each emotion class"
    )

    # Meta
    crisis_flag:       bool = Field(..., description="True if crisis was detected")
    language_detected: str  = Field(..., description="Detected input language: ar / en")
    model_version:     str  = Field(..., description="Model version identifier")
    inference_ms:      float = Field(..., description="Inference time in milliseconds")

    class Config:
        json_schema_extra = {
            "example": {
                "emotion":            "anxious",
                "confidence":         0.87,
                "stress_score":       0.91,
                "crisis_probability": 0.04,
                "depression_score":   0.12,
                "sentiment":          "negative",
                "sentiment_score":    -0.65,
                "all_scores":         {
                    "happy": 0.02, "sad": 0.05, "anxious": 0.87,
                    "stressed": 0.04, "depressed": 0.01,
                    "angry": 0.00, "neutral": 0.01, "crisis": 0.00
                },
                "crisis_flag":        False,
                "language_detected":  "ar",
                "model_version":      "camelbert_e5_0517",
                "inference_ms":       28.4,
            }
        }


class SentimentAnalysisResponse(EmotionResponse):
    """Extended response for text+face sentiment analysis."""
    has_face_data:          bool          = False
    face_dominant_emotion:  Optional[str] = None
    contradiction_detected: bool          = False
    match_score:            int           = Field(default=75, ge=0, le=100)
    verdict:                str           = Field(default="agree",
                                                  description="agree | mild | contra")
    insight:                str           = Field(default="",
                                                  description="AI-generated insight in Arabic")


class BatchEmotionResponse(BaseModel):
    results:          list[EmotionResponse]
    total:            int
    crisis_detected:  int   = Field(..., description="Number of crisis cases detected")
    processing_ms:    float = Field(..., description="Total batch processing time")


class ChatResponse(BaseModel):
    reply:     str
    is_crisis: bool = False
    timestamp: str


class HealthResponse(BaseModel):
    status:    str
    model:     str
    model_accuracy: Optional[float] = None
    device:    str
    uptime_s:  float
    timestamp: str
