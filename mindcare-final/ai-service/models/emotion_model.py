# ai-service/models/emotion_model.py
"""
Production emotion classifier — auto-selects best available model:
  1. Trained transformer (arabert/xlm)   → 88–94% accuracy
  2. TF-IDF baseline                     → 72–78% accuracy
  3. Keyword fallback                    → 55–65% accuracy
"""

import json
import numpy as np
from pathlib import Path
from dataclasses import dataclass

MODELS_DIR = Path(__file__).parent.parent / "trained_models"

LABELS   = ["happy","sad","anxious","stressed","depressed","angry","neutral","crisis"]
VALENCE  = {"happy":+0.90,"sad":-0.75,"anxious":-0.65,"stressed":-0.60,
            "depressed":-0.85,"angry":-0.70,"neutral":0.00,"crisis":-1.00}

@dataclass
class EmotionResult:
    dominant_emotion: str
    confidence_score: float
    all_scores:       dict
    sentiment:        str
    sentiment_score:  float
    model_used:       str = "keyword"


class TransformerPredictor:
    def __init__(self, model_path: str):
        from transformers import AutoTokenizer, AutoModelForSequenceClassification
        import torch
        self.device    = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.torch     = torch
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model     = AutoModelForSequenceClassification.from_pretrained(model_path)
        self.model.to(self.device); self.model.eval()
        meta_path = Path(model_path) / "training_meta.json"
        if meta_path.exists():
            with open(meta_path) as f:
                meta = json.load(f)
            self.id2label = {v: k for k, v in meta["labels"].items()}
        else:
            self.id2label = {i: l for i, l in enumerate(LABELS)}

    def predict(self, text: str) -> dict:
        import torch.nn.functional as F
        enc  = self.tokenizer(text, max_length=128, padding='max_length',
                              truncation=True, return_tensors='pt')
        enc  = {k: v.to(self.device) for k, v in enc.items()}
        with self.torch.no_grad():
            logits = self.model(**enc).logits
        probs    = F.softmax(logits, dim=-1).squeeze().cpu().numpy()
        scores   = {self.id2label[i]: float(round(probs[i], 4)) for i in range(len(probs))}
        dominant = max(scores, key=scores.get)
        return {"dominant": dominant, "confidence": scores[dominant], "all": scores}


class TfidfPredictor:
    def __init__(self):
        import joblib
        self.model   = joblib.load(MODELS_DIR / "baseline_model.pkl")
        self.vec     = joblib.load(MODELS_DIR / "tfidf_vectorizer.pkl")
        self.classes = self.model.classes_

    def predict(self, text: str) -> dict:
        vec   = self.vec.transform([text])
        pred  = self.model.predict(vec)[0]
        proba = self.model.predict_proba(vec)[0] if hasattr(self.model, 'predict_proba') else None
        scores = ({cls: float(round(p, 4)) for cls, p in zip(self.classes, proba)}
                  if proba is not None
                  else {l: (1.0 if l == pred else 0.0) for l in LABELS})
        return {"dominant": pred, "confidence": scores.get(pred, 0.7), "all": scores}


LEXICON = {
    "happy":     ["سعيد","فرحان","مبسوط","الحمد لله","ممتاز","رائع","أحب","happy","joy","love","great","wonderful","excited","grateful"],
    "sad":       ["حزين","بكاء","وحيد","وجع","تعبان","مكسور","sad","crying","lonely","broken","hopeless","tears"],
    "anxious":   ["قلقان","خايف","توتر","مضطرب","anxious","worried","nervous","scared","fear","panic"],
    "stressed":  ["مضغوط","مرهق","ضغط","إجهاد","stressed","overwhelmed","burnout","exhausted","pressure"],
    "depressed": ["مكتئب","يأس","إحباط","فراغ","لا فائدة","depressed","hopeless","empty","worthless","meaningless"],
    "angry":     ["غاضب","زعلان","تعصبت","angry","furious","rage","hate","frustrated","annoyed"],
    "crisis":    ["انتحار","أقتل نفسي","لا أريد العيش","إيذاء نفسي","suicide","kill myself","end my life","self harm"],
    "neutral":   ["عادي","أوكي","تمام","okay","fine","normal","alright"],
}

def _keyword_predict(text: str) -> dict:
    t      = text.lower()
    scores = {l: float(sum(1 for kw in kws if kw.lower() in t)) for l, kws in LEXICON.items()}
    total  = sum(scores.values())
    if total == 0:
        scores = {l: (1.0 if l == "neutral" else 0.0) for l in LEXICON}
    else:
        scores = {l: round(v/total, 3) for l, v in scores.items()}
    dominant = max(scores, key=scores.get)
    return {"dominant": dominant, "confidence": scores[dominant], "all": scores}


_predictor  = None
_model_used = "keyword"

def _load_predictor():
    global _predictor, _model_used
    for name in ["emotion_classifier_arabert","emotion_classifier_xlm","emotion_classifier_camelbert"]:
        path = MODELS_DIR / name
        if path.exists():
            try:
                _predictor = TransformerPredictor(str(path))
                _model_used = f"transformer:{name}"
                return
            except Exception: pass
    if (MODELS_DIR / "baseline_model.pkl").exists():
        try:
            _predictor = TfidfPredictor()
            _model_used = "tfidf_baseline"
            return
        except Exception: pass
    _model_used = "keyword"


def detect_emotion(text: str) -> EmotionResult:
    global _predictor, _model_used
    if _predictor is None and _model_used == "keyword":
        _load_predictor()
    result = _predictor.predict(text) if _predictor else _keyword_predict(text)
    dominant   = result["dominant"]
    all_scores = result["all"]
    for l in LABELS:
        if l not in all_scores:
            all_scores[l] = 0.0
    sent_score = VALENCE.get(dominant, 0.0)
    sentiment  = "positive" if sent_score > 0.2 else ("negative" if sent_score < -0.2 else "neutral")
    return EmotionResult(
        dominant_emotion = dominant,
        confidence_score = round(result["confidence"], 4),
        all_scores       = all_scores,
        sentiment        = sentiment,
        sentiment_score  = round(sent_score, 4),
        model_used       = _model_used,
    )


def get_model_info() -> dict:
    if _predictor is None: _load_predictor()
    return {
        "active_model": _model_used,
        "transformer_available": any(
            (MODELS_DIR / f"emotion_classifier_{m}").exists()
            for m in ["arabert","xlm","camelbert"]
        ),
        "tfidf_available": (MODELS_DIR / "baseline_model.pkl").exists(),
    }
