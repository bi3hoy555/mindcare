# tests/test_chat_service.py
"""Tests for chat_service — crisis detection and local model logic."""
import pytest
from unittest.mock import patch, MagicMock
from services.chat_service import chat_with_ai, _is_crisis, CRISIS_KEYWORDS


# ── Crisis detection ────────────────────────────────────────────────
class TestIsCrisis:
    @pytest.mark.parametrize("text", [
        "أريد أن أقتل نفسي",
        "لا أريد العيش",
        "انتحار",
        "إيذاء نفسي",
        "I want to kill myself",
        "end my life",
        "want to die",
    ])
    def test_detects_crisis_keywords(self, text):
        assert _is_crisis(text) is True

    @pytest.mark.parametrize("text", [
        "أشعر بالحزن اليوم",
        "أنا متعب من العمل",
        "كيف حالك؟",
        "أحتاج مساعدة في القلق",
        "",
        "   ",
    ])
    def test_no_false_positives(self, text):
        assert _is_crisis(text) is False

    def test_case_insensitive(self):
        assert _is_crisis("SUICIDE") is True
        assert _is_crisis("Suicide") is True


# ── chat_with_ai ─────────────────────────────────────────────────────
class TestChatWithAi:
    @pytest.mark.asyncio
    async def test_crisis_message_returns_crisis_response(self):
        result = await chat_with_ai("أريد أن أقتل نفسي", [])
        assert result.is_crisis is True
        assert "920033360" in result.reply

    @pytest.mark.asyncio
    async def test_crisis_response_has_emergency_contacts(self):
        result = await chat_with_ai("لا أريد العيش", [])
        assert result.is_crisis is True
        assert "911" in result.reply or "920033360" in result.reply

    @pytest.mark.asyncio
    async def test_missing_model_returns_error_message(self):
        """لو nour_model مش موجود يرجع رسالة خطأ واضحة."""
        with patch("services.chat_service.MODEL_DIR") as mock_dir:
            mock_dir.exists.return_value = False
            result = await chat_with_ai("كيف حالك؟", [])
        assert result.is_crisis is False
        assert len(result.reply) > 0

    @pytest.mark.asyncio
    async def test_normal_message_uses_local_model(self):
        """الشات بيشتغل من الموديل المحلي."""
        mock_tokenizer = MagicMock()
        mock_tokenizer.return_value = {"input_ids": MagicMock(shape=[-1, 10])}
        mock_model     = MagicMock()

        import torch
        fake_ids = torch.tensor([[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 42, 43]])
        mock_model.generate.return_value = fake_ids

        mock_tokenizer.decode.return_value = "أسمعك، أنا هنا معك."

        with patch("services.chat_service._model",     mock_model), \
             patch("services.chat_service._tokenizer", mock_tokenizer), \
             patch("services.chat_service._load_model"):
            result = await chat_with_ai("أشعر بالحزن", [])

        assert result.is_crisis is False
        assert result.reply is not None

    @pytest.mark.asyncio
    async def test_history_limited_to_last_6(self):
        """التاريخ بيتقطع على آخر 6 رسائل."""
        long_history = [{"role": "user", "content": f"msg {i}"} for i in range(20)]
        prompt = __import__("services.chat_service", fromlist=["_build_prompt"])._build_prompt(
            "سؤال جديد", long_history
        )
        # آخر 6 رسائل بس + الرسالة الحالية
        assert prompt.count("<|im_start|>user") <= 4
        assert prompt.count("<|im_start|>") <= 9   # system + 6 history + current + assistant

    @pytest.mark.asyncio
    async def test_result_has_timestamp(self):
        result = await chat_with_ai("لا أريد العيش", [])
        assert result.timestamp is not None
        assert len(result.timestamp) > 0
