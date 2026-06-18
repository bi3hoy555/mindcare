#!/usr/bin/env python3
# transformer_training/inference.py
"""
Production inference engine — fast, API-ready, GPU/CPU fallback.

Output format:
{
    "emotion":           "sad",
    "confidence":        0.91,
    "all_scores":        {"happy": 0.02, "sad": 0.91, ...},
    "crisis_probability":0.04,
    "stress_score":      0.12,
    "sentiment":         "negative",
    "sentiment_score":   -0.75,
    "model_version":     "camelbert_e5_0517",
    "language_detected": "ar"
}

Usage:
  from inference import EmotionInferenceEngine
  engine = EmotionInferenceEngine("checkpoints/run_01/best_model")
  result = engine.predict("أنا حزين جداً")
  results = engine.predict_batch(["text1", "text2", ...])
"""

import sys, json, re, logging, time
from pathlib import Path
from typing import Union
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

sys.path.insert(0, str(Path(__file__).parent))
from config import LABELS, LABEL_NAMES, NUM_CLASSES

logger = logging.getLogger(__name__)

# ── Sentiment valence ─────────────────────────────────────────────────
VALENCE: dict[str, float] = {
    "happy":     +0.90,
    "sad":       -0.75,
    "anxious":   -0.65,
    "stressed":  -0.60,
    "depressed": -0.85,
    "angry":     -0.70,
    "neutral":    0.00,
    "crisis":    -1.00,
}

# ── Crisis keywords for fast pre-check (before model inference) ──────
CRISIS_KEYWORDS = [
    "انتحار","أقتل نفسي","لا أريد العيش","إيذاء نفسي","أتمنى لو مت",
    "suicide","kill myself","end my life","self harm","want to die",
    "cut myself","overdose","no reason to live",
]


def _detect_language(text: str) -> str:
    arabic_chars = len(re.findall(r'[\u0600-\u06ff]', text))
    return 'ar' if arabic_chars / max(len(text.replace(' ', '')), 1) > 0.25 else 'en'


# ══════════════════════════════════════════════════════════════════════
#  INFERENCE ENGINE
# ══════════════════════════════════════════════════════════════════════
class EmotionInferenceEngine:
    """
    Production inference engine with:
    - Fast single + batch prediction
    - GPU/CPU auto-fallback
    - Custom crisis threshold
    - Caching / warm-up
    - API-ready output format
    """

    def __init__(
        self,
        model_path:       str,
        crisis_threshold: float = 0.35,
        device:           str   = "auto",
        max_len:          int   = 128,
        batch_size:       int   = 32,
    ):
        self.crisis_threshold = crisis_threshold
        self.max_len          = max_len
        self.batch_size       = batch_size
        self.model_path       = Path(model_path)

        # Device setup
        if device == "auto":
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)

        # Load model
        self._load_model(model_path)

        # Warm up (first inference is slow due to JIT compilation)
        self._warmup()

        logger.info(f"  ✅ Engine ready on {self.device} | crisis_threshold={crisis_threshold}")

    def _load_model(self, model_path: str):
        print(f"  🔄 Loading inference model from {model_path}...")
        t0 = time.time()

        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model     = AutoModelForSequenceClassification.from_pretrained(
            model_path,
            num_labels = NUM_CLASSES,
        )
        self.model.to(self.device)
        self.model.eval()

        # Load version info
        meta_path = Path(model_path) / "training_meta.json"
        if meta_path.exists():
            with open(meta_path) as f:
                meta = json.load(f)
            self.version  = meta.get("run_name", Path(model_path).name)
            self.accuracy = meta.get("accuracy", None)
        else:
            meta_path2 = Path(model_path) / "meta.json"
            if meta_path2.exists():
                with open(meta_path2) as f:
                    meta = json.load(f)
            self.version  = Path(model_path).name
            self.accuracy = None

        elapsed = time.time() - t0
        print(f"  ✅ Model loaded in {elapsed:.1f}s | version: {self.version}")

    def _warmup(self):
        """Run one dummy inference to compile CUDA kernels."""
        try:
            _ = self.predict("test warm up")
        except Exception:
            pass

    # ── Core prediction ────────────────────────────────────────────────
    @torch.no_grad()
    def predict(self, text: str) -> dict:
        """
        Predict emotion for a single text.

        Returns production-ready dict with all scores.
        """
        if not isinstance(text, str) or not text.strip():
            return self._empty_result("neutral", 0.0)

        text = text.strip()

        # Fast crisis keyword check (no model needed)
        pre_crisis = any(kw.lower() in text.lower() for kw in CRISIS_KEYWORDS)

        # Tokenize
        enc = self.tokenizer(
            text,
            max_length     = self.max_len,
            padding        = 'max_length',
            truncation     = True,
            return_tensors = 'pt',
        )
        enc = {k: v.to(self.device) for k, v in enc.items()}

        # Inference
        ctx = (torch.cuda.amp.autocast()
               if torch.cuda.is_available() else __import__('contextlib').nullcontext())
        with ctx:
            logits = self.model(**enc).logits

        probs = torch.softmax(logits, dim=-1).squeeze().cpu().numpy()
        scores = {LABEL_NAMES[i]: round(float(probs[i]), 4) for i in range(NUM_CLASSES)}

        # Apply crisis threshold
        crisis_idx  = LABELS["crisis"]
        crisis_prob = float(probs[crisis_idx])

        if crisis_prob >= self.crisis_threshold or pre_crisis:
            dominant   = "crisis"
            confidence = max(crisis_prob, 0.85 if pre_crisis else crisis_prob)
        else:
            dominant   = max(scores, key=scores.get)
            confidence = scores[dominant]

        # Sentiment
        sent_score = VALENCE.get(dominant, 0.0)
        if sent_score > 0.2:     sentiment = "positive"
        elif sent_score < -0.2:  sentiment = "negative"
        else:                    sentiment = "neutral"

        return {
            "emotion":            dominant,
            "confidence":         round(confidence, 4),
            "all_scores":         scores,
            "crisis_probability": round(crisis_prob, 4),
            "stress_score":       round(scores.get("stressed", 0) + scores.get("anxious", 0), 4),
            "depression_score":   round(scores.get("depressed", 0) + scores.get("sad", 0), 4),
            "sentiment":          sentiment,
            "sentiment_score":    round(sent_score, 4),
            "model_version":      self.version,
            "language_detected":  _detect_language(text),
            "crisis_flag":        dominant == "crisis" or pre_crisis,
        }

    @torch.no_grad()
    def predict_batch(self, texts: list[str]) -> list[dict]:
        """
        Efficient batch prediction.
        Splits into micro-batches to avoid OOM.
        """
        if not texts:
            return []

        results = []
        for i in range(0, len(texts), self.batch_size):
            batch_texts = texts[i:i + self.batch_size]
            batch_texts = [t.strip() if isinstance(t, str) else "" for t in batch_texts]

            enc = self.tokenizer(
                batch_texts,
                max_length  = self.max_len,
                padding     = True,
                truncation  = True,
                return_tensors = 'pt',
            )
            enc = {k: v.to(self.device) for k, v in enc.items()}

            ctx = (torch.cuda.amp.autocast()
                   if torch.cuda.is_available() else __import__('contextlib').nullcontext())
            with ctx:
                logits = self.model(**enc).logits

            probs_batch = torch.softmax(logits, dim=-1).cpu().numpy()
            crisis_idx  = LABELS["crisis"]

            for j, (text, probs) in enumerate(zip(batch_texts, probs_batch)):
                scores     = {LABEL_NAMES[k]: round(float(probs[k]), 4) for k in range(NUM_CLASSES)}
                crisis_prob= float(probs[crisis_idx])
                pre_crisis = any(kw.lower() in text.lower() for kw in CRISIS_KEYWORDS)

                if crisis_prob >= self.crisis_threshold or pre_crisis:
                    dominant   = "crisis"
                    confidence = max(crisis_prob, 0.85 if pre_crisis else crisis_prob)
                else:
                    dominant   = max(scores, key=scores.get)
                    confidence = scores[dominant]

                sent_score = VALENCE.get(dominant, 0.0)
                results.append({
                    "emotion":            dominant,
                    "confidence":         round(confidence, 4),
                    "all_scores":         scores,
                    "crisis_probability": round(crisis_prob, 4),
                    "stress_score":       round(scores.get("stressed",0)+scores.get("anxious",0), 4),
                    "depression_score":   round(scores.get("depressed",0)+scores.get("sad",0), 4),
                    "sentiment":          "positive" if sent_score>0.2 else ("negative" if sent_score<-0.2 else "neutral"),
                    "sentiment_score":    round(sent_score, 4),
                    "model_version":      self.version,
                    "language_detected":  _detect_language(text),
                    "crisis_flag":        dominant == "crisis" or pre_crisis,
                })

        return results

    def _empty_result(self, emotion: str, confidence: float) -> dict:
        return {
            "emotion":            emotion,
            "confidence":         confidence,
            "all_scores":         {l: 0.0 for l in LABEL_NAMES},
            "crisis_probability": 0.0,
            "stress_score":       0.0,
            "depression_score":   0.0,
            "sentiment":          "neutral",
            "sentiment_score":    0.0,
            "model_version":      getattr(self, 'version', 'unknown'),
            "language_detected":  "unknown",
            "crisis_flag":        False,
        }

    def tune_crisis_threshold(
        self, val_path: str, target_recall: float = 0.90
    ) -> float:
        """
        Auto-tune crisis threshold to achieve target recall on validation set.
        Returns the optimal threshold.
        """
        import pandas as pd
        from sklearn.metrics import recall_score

        df      = pd.read_csv(val_path)
        df      = df[df['label'].isin(LABEL_NAMES)]
        texts   = df['text'].tolist()
        y_true  = [LABELS[l] for l in df['label']]
        crisis_idx = LABELS["crisis"]

        # Get raw probabilities (no threshold applied)
        enc = self.tokenizer(texts, max_length=self.max_len, padding=True,
                             truncation=True, return_tensors='pt')
        enc = {k: v.to(self.device) for k, v in enc.items()}
        with torch.no_grad():
            probs = torch.softmax(self.model(**enc).logits, dim=-1).cpu().numpy()
        crisis_probs = probs[:, crisis_idx]

        # Try thresholds from 0.10 to 0.60
        best_threshold = 0.35
        best_f1        = 0.0
        results        = []

        for thr in np.arange(0.10, 0.61, 0.05):
            y_pred = probs.argmax(axis=-1).copy()
            y_pred[crisis_probs >= thr] = crisis_idx
            recall = recall_score(y_true, y_pred, labels=[crisis_idx], average='macro', zero_division=0)
            from sklearn.metrics import f1_score as f1
            f1_val = f1(y_true, y_pred, labels=[crisis_idx], average='macro', zero_division=0)
            results.append((thr, recall, f1_val))
            if recall >= target_recall and f1_val > best_f1:
                best_f1        = f1_val
                best_threshold = thr

        print(f"\n── Crisis Threshold Tuning (target recall={target_recall:.0%}) ──")
        print(f"  {'Threshold':<12} {'Crisis Recall':<16} {'Crisis F1'}")
        for thr, rec, f1v in results:
            flag = " ← best" if abs(thr - best_threshold) < 0.001 else ""
            print(f"  {thr:<12.2f} {rec:<16.2%} {f1v:.4f}{flag}")

        self.crisis_threshold = best_threshold
        print(f"\n  ✅ Optimal threshold: {best_threshold:.2f}")
        return best_threshold


# ══════════════════════════════════════════════════════════════════════
#  CONVENIENCE FUNCTION (for FastAPI integration)
# ══════════════════════════════════════════════════════════════════════
_global_engine: EmotionInferenceEngine | None = None

def get_engine(model_path: str = None, **kwargs) -> EmotionInferenceEngine:
    """
    Returns a singleton inference engine.
    Call once at startup; reuse for all requests.

    Usage in FastAPI:
        from inference import get_engine
        engine = get_engine("checkpoints/run_01/best_model")

        @app.post("/emotion/detect")
        def detect(req: EmotionRequest):
            return engine.predict(req.text)
    """
    global _global_engine
    if _global_engine is None:
        if model_path is None:
            # Try to auto-find best model
            ckpt_dir = Path(__file__).parent / "checkpoints"
            candidates = sorted(ckpt_dir.glob("*/best_model"))
            if candidates:
                model_path = str(candidates[-1])
                print(f"  Auto-detected model: {model_path}")
            else:
                raise ValueError("No model_path provided and no saved model found")
        _global_engine = EmotionInferenceEngine(model_path, **kwargs)
    return _global_engine


# ══════════════════════════════════════════════════════════════════════
#  CLI / DEMO
# ══════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument('--model-path',       required=True,  dest='model_path')
    parser.add_argument('--text',             default=None)
    parser.add_argument('--batch-file',       default=None,   dest='batch_file')
    parser.add_argument('--crisis-threshold', type=float, default=0.35, dest='crisis_threshold')
    parser.add_argument('--tune-threshold',   action='store_true', dest='tune')
    parser.add_argument('--val-path',         default=None,   dest='val_path')
    args = parser.parse_args()

    engine = EmotionInferenceEngine(args.model_path, crisis_threshold=args.crisis_threshold)

    # Threshold tuning
    if args.tune and args.val_path:
        best_thr = engine.tune_crisis_threshold(args.val_path)
        print(f"\nRecommended: --crisis-threshold {best_thr:.2f}")

    # Single prediction
    if args.text:
        result = engine.predict(args.text)
        print(f"\nInput:  {args.text}")
        print(f"Result: {json.dumps(result, ensure_ascii=False, indent=2)}")

    # Batch from file
    elif args.batch_file:
        with open(args.batch_file) as f:
            texts = [line.strip() for line in f if line.strip()]
        results = engine.predict_batch(texts)
        for text, res in zip(texts, results):
            flag = " 🚨 CRISIS" if res["crisis_flag"] else ""
            print(f"  {res['emotion']:<12} ({res['confidence']:.0%}){flag} | {text[:50]}")

    # Interactive demo
    else:
        demo_texts = [
            "أنا سعيد جداً اليوم، الحمد لله على كل حاجة",
            "I feel so sad and hopeless, nothing matters anymore",
            "مش قادر أنام من القلق، بفكر في كل حاجة ممكن تحصل",
            "I want to end my life, I can't take this pain anymore",
            "Just a normal day at work, nothing special",
            "الضغط فوق طاقتي ومش قادر أكمل",
            "Finally got the promotion! Life is amazing!",
            "لا أريد العيش بعد كل اللي حصل",
        ]

        print("\n── Inference Demo ──\n")
        print(f"  {'Emotion':<14} {'Conf':<8} {'Crisis%':<10} {'Stress':<10} {'Text'}")
        print("  " + "─" * 70)

        results = engine.predict_batch(demo_texts)
        for text, r in zip(demo_texts, results):
            flag = " 🚨" if r["crisis_flag"] else ""
            print(f"  {r['emotion']:<14} {r['confidence']:<8.2%} "
                  f"{r['crisis_probability']:<10.2%} {r['stress_score']:<10.2%} "
                  f"{text[:40]}{flag}")
