# routers/addiction.py
"""
Mobile addiction analysis — Task 3 Integration.
POST /api/v1/addiction/analyze
"""
import logging
from typing import List

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from services.addiction_service import analyze_addiction

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/addiction", tags=["Addiction Analysis"])


class AddictionInput(BaseModel):
    daily_screen_time:  float = Field(...,  ge=0, le=24,  description="شاشة يومية (ساعات)")
    social_media_usage: float = Field(...,  ge=0, le=24,  description="سوشيال ميديا (ساعات/يوم)")
    total_app_usage:    float = Field(...,  ge=0, le=24,  description="إجمالي التطبيقات (ساعات)")
    number_of_apps:     int   = Field(...,  ge=0, le=100, description="عدد التطبيقات المستخدمة يومياً")
    productivity_usage: float = Field(0.0, ge=0, le=24,  description="تطبيقات إنتاجية (ساعات)")
    gaming_usage:       float = Field(0.0, ge=0, le=24,  description="ألعاب (ساعات/يوم)")
    age:                int   = Field(25,  ge=10, le=80,  description="العمر")


class AddictionResponse(BaseModel):
    score:      float
    level:      str
    level_ar:   str
    color:      str
    emoji:      str
    summary_ar: str
    tips:       List[str]


@router.post(
    "/analyze",
    response_model=AddictionResponse,
    summary="Analyze mobile addiction score (Task 3)",
)
async def analyze_mobile_addiction(data: AddictionInput):
    try:
        result = analyze_addiction(
            daily_screen_time  = data.daily_screen_time,
            social_media_usage = data.social_media_usage,
            total_app_usage    = data.total_app_usage,
            number_of_apps     = data.number_of_apps,
            productivity_usage = data.productivity_usage,
            gaming_usage       = data.gaming_usage,
            age                = data.age,
        )
        return AddictionResponse(**result)
    except Exception as exc:
        logger.exception("Addiction analysis error")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
