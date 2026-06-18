# core/model_manager.py
"""
Singleton model manager — loads once, serves forever.

Optimizations applied:
  1. torch.compile (PyTorch 2.0) — 15–30% faster inference
  2. FP16 inference — 2× throughput on GPU
  3. eval() mode — disables dropout
  4. no_grad context — no gradient computation
  5. pin_memory — faster CPU→GPU transfer
  6. Warm-up on startup — JIT compile before first request
"""

import os
import json
import logging
import time
from pathlib import Path
from typing import Optional
import numpy as np
import asyncio
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

logger = logging.getLogger(__name__)

# ── Label map ─────────────────────────────────────────────────────────
LABELS = {
    "happy": 0, "sad": 1, "anxious": 2, "stressed": 3,
    "depressed": 4, "angry": 5, "neutral": 6, "crisis": 7,
}
LABEL_NAMES  = list(LABELS.keys())
NUM_CLASSES  = len(LABELS)

# Sentiment valence map
VALENCE = {
    "happy": +0.90, "sad": -0.75, "anxious": -0.65, "stressed": -0.60,
    "depressed": -0.85, "angry": -0.70, "neutral": 0.00, "crisis": -1.00,
}

# Crisis keywords for fast pre-screening (no model needed)
CRISIS_KEYWORDS = [
    "انتحار", "أقتل نفسي", "لا أريد العيش", "إيذاء نفسي",
    "أتمنى لو مت", "suicide", "kill myself", "end my life",
    "self harm", "want to die", "cut myself",
]


# ══════════════════════════════════════════════════════════════════════
#  MODEL MANAGER  (Singleton)
# ══════════════════════════════════════════════════════════════════════
class ModelManager:
    """
    Singleton that holds the loaded transformer model.
    Thread-safe for concurrent FastAPI requests.
    """

    _instance:   Optional['ModelManager'] = None
    _initialized: bool = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        self.model:     Optional[torch.nn.Module] = None
        self.tokenizer: Optional[AutoTokenizer]   = None
        self.device:    torch.device              = self._get_device()
        self.model_version:  str                  = "not_loaded"
        self.model_accuracy: Optional[float]      = None
        self.crisis_threshold: float              = 0.35
        self.max_len:    int                      = 128
        self._is_ready:  bool                     = False
        self._load_time: float                    = 0.0
        self._startup:   float                    = time.time()
        self._lock:      asyncio.Lock              = asyncio.Lock()

    @staticmethod
    def _get_device() -> torch.device:
        if torch.cuda.is_available():
            name = torch.cuda.get_device_name(0)
            vram = torch.cuda.get_device_properties(0).total_memory / 1e9
            logger.info(f"GPU: {name} ({vram:.1f}GB)")
            return torch.device("cuda")
        logger.warning("No GPU — running on CPU")
        return torch.device("cpu")

    # ── Load ─────────────────────────────────────────────────────────
    def load(self, model_path: str, crisis_threshold: float = 0.35,
             compile_model: bool = True):
        """
        Load model from path with all optimizations.
        Call once at FastAPI startup.
        """
        t0         = time.time()
        model_path = Path(model_path)

        if not model_path.exists():
            logger.error(f"Model path not found: {model_path}")
            self._is_ready = False
            return False

        logger.info(f"Loading model from: {model_path}")

        # ── Tokenizer ──────────────────────────────────────────────
        self.tokenizer = AutoTokenizer.from_pretrained(str(model_path))

        # ── Model ──────────────────────────────────────────────────
        self.model = AutoModelForSequenceClassification.from_pretrained(
            str(model_path),
            num_labels        = NUM_CLASSES,
            torch_dtype       = torch.float16 if self.device.type == "cuda" else torch.float32,
            low_cpu_mem_usage = True,
        )
        self.model.to(self.device)
        self.model.eval()

        # ── Optimization 1: torch.compile (PyTorch 2.0+) ──────────
        if compile_model and torch.__version__ >= "2.0":
            try:
                self.model = torch.compile(
                    self.model,
                    mode    = "reduce-overhead",   # best for repeated same-shape inputs
                    fullgraph = False,
                )
                logger.info("✅ torch.compile applied (reduce-overhead mode)")
            except Exception as e:
                logger.warning(f"torch.compile failed (non-critical): {e}")

        # ── Load metadata ──────────────────────────────────────────
        self.crisis_threshold = crisis_threshold
        meta_paths = [model_path/"training_meta.json", model_path/"meta.json"]
        for mp in meta_paths:
            if mp.exists():
                with open(mp) as f:
                    meta = json.load(f)
                self.model_version  = meta.get("run_name", model_path.name)
                self.model_accuracy = meta.get("accuracy")
                # Use saved max_len if available
                self.max_len        = meta.get("max_len", 128)
                logger.info(f"Model: {self.model_version} | "
                            f"Accuracy: {(self.model_accuracy or 0)*100:.1f}%")
                break
        else:
            self.model_version = model_path.name

        self._load_time = time.time() - t0
        self._is_ready  = True
        logger.info(f"Model ready in {self._load_time:.2f}s")

        # ── Warm-up (compile CUDA kernels before first real request) ─
        self._warmup()
        return True

    def _warmup(self, n: int = 3):
        """Run dummy inferences to warm up CUDA kernels."""
        dummy = "warmup text for cuda kernel compilation"
        for _ in range(n):
            try:
                self._run_inference([dummy])
            except Exception:
                pass
        logger.info("✅ Model warmed up")

    # ── Core inference ────────────────────────────────────────────────
    @torch.no_grad()
    def _run_inference(self, texts: list[str]) -> np.ndarray:
        """
        Core tokenize + forward pass.
        Returns numpy array of shape [N, num_classes].
        """
        enc = self.tokenizer(
            texts,
            max_length     = self.max_len,
            padding        = True,       # pad to longest in batch
            truncation     = True,
            return_tensors = "pt",
        )
        enc = {k: v.to(self.device, non_blocking=True) for k, v in enc.items()}

        # FP16 autocast on GPU
        ctx = (torch.cuda.amp.autocast()
               if self.device.type == "cuda"
               else __import__('contextlib').nullcontext())

        with ctx:
            logits = self.model(**enc).logits

        probs = torch.softmax(logits, dim=-1)
        return probs.cpu().float().numpy()   # always return float32

    async def predict_single_async(self, text: str,
                                   crisis_threshold: Optional[float] = None) -> dict:
        """Thread-safe async wrapper — serialises concurrent GPU inference."""
        async with self._lock:
            return self.predict_single(text, crisis_threshold)

    def predict_single(self, text: str,
                       crisis_threshold: Optional[float] = None) -> dict:
        """Predict emotion for a single text with timing."""
        t0  = time.time()
        thr = crisis_threshold if crisis_threshold is not None else self.crisis_threshold

        # Fast crisis keyword pre-check
        pre_crisis = any(kw.lower() in text.lower() for kw in CRISIS_KEYWORDS)

        probs       = self._run_inference([text])[0]
        elapsed_ms  = (time.time() - t0) * 1000

        return self._build_result(text, probs, thr, pre_crisis, elapsed_ms)

    def predict_batch(self, texts: list[str],
                      crisis_threshold: Optional[float] = None) -> list[dict]:
        """Predict emotions for a batch of texts."""
        t0  = time.time()
        thr = crisis_threshold if crisis_threshold is not None else self.crisis_threshold

        all_probs  = self._run_inference(texts)
        elapsed_ms = (time.time() - t0) * 1000
        per_item   = elapsed_ms / max(len(texts), 1)

        results = []
        for i, (text, probs) in enumerate(zip(texts, all_probs)):
            pre_crisis = any(kw.lower() in text.lower() for kw in CRISIS_KEYWORDS)
            results.append(self._build_result(text, probs, thr, pre_crisis, per_item))

        return results

    def _build_result(self, text: str, probs: np.ndarray,
                      crisis_threshold: float,
                      pre_crisis: bool, inference_ms: float) -> dict:
        """Convert raw probabilities → structured result dict."""
        import re
        scores      = {LABEL_NAMES[i]: round(float(probs[i]), 4) for i in range(NUM_CLASSES)}
        crisis_prob = float(probs[LABELS["crisis"]])

        # Apply crisis threshold (lower = more sensitive)
        if crisis_prob >= crisis_threshold or pre_crisis:
            dominant   = "crisis"
            confidence = max(crisis_prob, 0.88 if pre_crisis else crisis_prob)
        else:
            dominant   = max(scores, key=scores.get)
            confidence = scores[dominant]

        # Composite scores
        stress_score     = round(scores.get("stressed", 0) + scores.get("anxious", 0), 4)
        depression_score = round(scores.get("depressed", 0) + scores.get("sad", 0), 4)

        # Sentiment
        sent_score = VALENCE.get(dominant, 0.0)
        if sent_score > 0.2:    sentiment = "positive"
        elif sent_score < -0.2: sentiment = "negative"
        else:                   sentiment = "neutral"

        # Language detection
        arabic = len(re.findall(r'[\u0600-\u06ff]', text))
        lang   = "ar" if arabic / max(len(text.replace(' ', '')), 1) > 0.25 else "en"

        return {
            "emotion":            dominant,
            "confidence":         round(confidence, 4),
            "stress_score":       stress_score,
            "crisis_probability": round(crisis_prob, 4),
            "depression_score":   depression_score,
            "sentiment":          sentiment,
            "sentiment_score":    round(sent_score, 4),
            "all_scores":         scores,
            "crisis_flag":        dominant == "crisis" or pre_crisis,
            "language_detected":  lang,
            "model_version":      self.model_version,
            "inference_ms":       round(inference_ms, 2),
        }

    # ── Properties ────────────────────────────────────────────────────
    @property
    def is_ready(self) -> bool:
        return self._is_ready and self.model is not None

    @property
    def uptime(self) -> float:
        return time.time() - self._startup

    def get_info(self) -> dict:
        return {
            "ready":          self.is_ready,
            "version":        self.model_version,
            "accuracy":       self.model_accuracy,
            "device":         str(self.device),
            "max_len":        self.max_len,
            "crisis_threshold": self.crisis_threshold,
            "load_time_s":    round(self._load_time, 2),
            "uptime_s":       round(self.uptime, 1),
        }


# ── Global singleton ──────────────────────────────────────────────────
model_manager = ModelManager()
