# core/config.py
"""
App configuration loaded from environment variables.
All settings in one place — easy to change for deployment.
"""

from pathlib import Path
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── App ────────────────────────────────────────────────────────
    app_name:    str = "Mental Health AI Service"
    app_version: str = "2.0.0"
    debug:       bool = False
    port:        int  = 8000

    # ── Emotion Model ──────────────────────────────────────────────
    model_path: str = str(
        Path(__file__).parent.parent / "transformer_training" / "checkpoints" / "best_model"
    )
    fallback_model_path: str = str(
        Path(__file__).parent.parent / "trained_models"
    )
    crisis_threshold: float = 0.35
    max_text_length:  int   = 2000
    batch_size_limit: int   = 50
    compile_model:    bool  = True      # torch.compile for speed

    # ── Nour Chat Model (local) ────────────────────────────────────
    nour_model_path: str = str(
        Path(__file__).parent.parent / "nour_model"
    )
    chat_max_tokens: int = 120

    # ── CORS ───────────────────────────────────────────────────────
    allowed_origins: list[str] = ["*"]

    # ── Rate limiting ──────────────────────────────────────────────
    rate_limit_per_minute: int = 60

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
