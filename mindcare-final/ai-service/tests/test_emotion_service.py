# tests/test_emotion_service.py
"""Tests for emotion_service — text sanitization and preprocessing."""
import pytest
from services.emotion_service import sanitize_text, _get_dominant_face, _compute_match_score


# ── sanitize_text ────────────────────────────────────────────────────
class TestSanitizeText:
    def test_strips_whitespace(self):
        assert sanitize_text("  مرحبا  ") == "مرحبا"

    def test_collapses_multiple_spaces(self):
        result = sanitize_text("كلمة   كلمة   كلمة")
        assert "  " not in result

    def test_removes_html_tags(self):
        result = sanitize_text("<b>نص</b> عادي <span class='x'>آخر</span>")
        assert "<" not in result
        assert "نص" in result
        assert "عادي" in result

    def test_removes_urls(self):
        result = sanitize_text("زر https://example.com للمزيد")
        assert "https://" not in result
        assert "example.com" not in result

    def test_removes_www_urls(self):
        result = sanitize_text("زر www.example.com للمزيد")
        assert "www." not in result

    def test_empty_string(self):
        assert sanitize_text("") == ""

    def test_arabic_text_preserved(self):
        text = "أشعر بالقلق والتوتر اليوم"
        assert sanitize_text(text) == text

    def test_mixed_content(self):
        result = sanitize_text("<p>أحتاج مساعدة</p> https://help.com")
        assert "أحتاج مساعدة" in result
        assert "<p>" not in result
        assert "https://" not in result


# ── _get_dominant_face ───────────────────────────────────────────────
class TestGetDominantFace:
    def test_returns_highest_score(self):
        face_data = {"happy": 0.8, "sad": 0.1, "neutral": 0.1}
        emotion, score = _get_dominant_face(face_data)
        assert emotion == "happy"
        assert score == pytest.approx(0.8)

    def test_empty_dict_returns_neutral(self):
        emotion, score = _get_dominant_face({})
        assert emotion == "neutral"
        assert score == 0.0

    def test_all_equal_returns_one(self):
        face_data = {"happy": 0.5, "sad": 0.5}
        emotion, score = _get_dominant_face(face_data)
        assert emotion in ("happy", "sad")
        assert score == pytest.approx(0.5)


# ── _compute_match_score ─────────────────────────────────────────────
class TestComputeMatchScore:
    def test_same_emotion_high_score(self):
        score = _compute_match_score("happy", "happy")
        assert score >= 80

    def test_opposite_valence_low_score(self):
        # happy (positive) vs sad (negative) → contradiction
        score = _compute_match_score("happy", "sad")
        assert score <= 40

    def test_neutral_mid_score(self):
        score = _compute_match_score("happy", "neutral")
        assert 30 <= score <= 70

    def test_both_negative_higher_than_opposite(self):
        same_valence = _compute_match_score("sad", "angry")
        opposite     = _compute_match_score("happy", "sad")
        assert same_valence > opposite
