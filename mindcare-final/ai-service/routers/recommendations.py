# routers/recommendations.py
"""
Mood-based recommendations router.
Reads mindcare_recommendations.csv and returns
movies/books filtered by mood, sorted by rating.
"""

import logging
from pathlib import Path
from functools import lru_cache

import pandas as pd
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/recommendations", tags=["Recommendations"])

DATASET_PATH = Path(__file__).parent.parent / "dataset" / "mindcare_recommendations.csv"

VALID_MOODS = {"happy", "sad", "anxious", "stressed", "depressed", "angry", "neutral", "crisis"}
VALID_TYPES = {"movie", "book", "all"}


# ── Response schema ───────────────────────────────────────
class RecommendationItem(BaseModel):
    id:        int
    type:      str
    title:     str
    description: str
    mood_tags: str
    genre:     str
    rating:    float
    language:  str
    reason_ar: str


class RecommendationResponse(BaseModel):
    mood:    str
    total:   int
    items:   list[RecommendationItem]


# ── Load dataset once ─────────────────────────────────────
@lru_cache(maxsize=1)
def _load_dataset() -> pd.DataFrame:
    if not DATASET_PATH.exists():
        logger.error(f"Dataset not found: {DATASET_PATH}")
        return pd.DataFrame()
    df = pd.read_csv(DATASET_PATH, encoding="utf-8-sig")
    logger.info(f"✅ Recommendations dataset loaded: {len(df):,} rows")
    return df


# ── Endpoint ──────────────────────────────────────────────
@router.get(
    "",
    response_model=RecommendationResponse,
    summary="Get mood-based movie & book recommendations",
    description="Returns movies and books from the MindCare dataset filtered by mood.",
)
async def get_recommendations(
    mood:    str = Query(...,  description="User mood — one of: happy, sad, anxious, stressed, depressed, angry, neutral, crisis"),
    type:    str = Query("all", description="Content type: movie | book | all"),
    limit:   int = Query(10,   ge=1, le=50, description="Number of results"),
    offset:  int = Query(0,    ge=0,        description="Pagination offset"),
):
    mood = mood.lower().strip()
    type = type.lower().strip()

    if mood not in VALID_MOODS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid mood '{mood}'. Valid: {sorted(VALID_MOODS)}"
        )
    if type not in VALID_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid type '{type}'. Valid: {sorted(VALID_TYPES)}"
        )

    df = _load_dataset()
    if df.empty:
        raise HTTPException(status_code=503, detail="Recommendations dataset not available")

    # Filter by mood
    filtered = df[df["mood_tags"] == mood].copy()

    # Filter by type
    if type != "all":
        filtered = filtered[filtered["type"] == type]

    # Sort by rating descending, shuffle slightly for variety
    filtered = (
        filtered
        .sort_values("rating", ascending=False)
        .drop_duplicates(subset=["title"])
        .iloc[offset: offset + limit]
    )

    items = [
        RecommendationItem(
            id=int(row["id"]),
            type=str(row["type"]),
            title=str(row["title"]),
            description=str(row["description"]),
            mood_tags=str(row["mood_tags"]),
            genre=str(row["genre"]),
            rating=float(row["rating"]),
            language=str(row["language"]),
            reason_ar=str(row["reason_ar"]),
        )
        for _, row in filtered.iterrows()
    ]

    return RecommendationResponse(
        mood=mood,
        total=len(filtered),
        items=items,
    )
