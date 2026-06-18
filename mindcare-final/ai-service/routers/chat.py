# routers/chat.py
"""Chat router — conversational AI support."""

import logging
from fastapi import APIRouter
from core.schemas import ChatRequest, ChatResponse
from services.chat_service import chat_with_ai

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post(
    "",
    response_model = ChatResponse,
    summary        = "Chat with mental health AI assistant (نور)",
)
async def chat(req: ChatRequest):
    """
    Send a message to the AI mental health assistant.

    - Responds in Arabic
    - Maintains conversation context (last 10 messages)
    - Auto-detects crisis language and returns emergency resources
    """
    return await chat_with_ai(req.message, req.history)
