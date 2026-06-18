# routers/media_recommendations.py
"""
AI-powered media recommendations — Task 1 Integration.
GET /api/v1/media-recommendations?mood=sad&limit=6
"""
import logging
from typing import List

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from services.media_rec_service import get_media_recommendations

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/media-recommendations", tags=["Media Recommendations"])

VALID_MOODS = {"happy", "sad", "anxious", "stressed", "depressed", "angry", "neutral", "crisis"}


class MediaItem(BaseModel):
    id:       int
    type:     str        # "movie" | "book"
    title:    str
    overview: str
    genres:   str
    mood:     str
    rating:   float
    year:     int


class MediaRecsResponse(BaseModel):
    mood:   str
    movies: List[MediaItem]
    books:  List[MediaItem]


@router.get(
    "",
    response_model=MediaRecsResponse,
    summary="Get mood-based book & movie recommendations (Task 1)",
)
async def get_ai_media_recs(
    mood:  str = Query(..., description="Mood: happy|sad|anxious|stressed|depressed|angry|neutral|crisis"),
    limit: int = Query(6,   ge=1, le=15, description="Items per category"),
):
    mood = mood.lower().strip()
    if mood not in VALID_MOODS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid mood '{mood}'. Valid: {sorted(VALID_MOODS)}",
        )
    try:
        result = get_media_recommendations(mood, limit)
        return MediaRecsResponse(
            mood=result["mood"],
            movies=[MediaItem(**m) for m in result["movies"]],
            books=[MediaItem(**b) for b in result["books"]],
        )
    except Exception as exc:
        logger.exception("Media recommendations error")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
