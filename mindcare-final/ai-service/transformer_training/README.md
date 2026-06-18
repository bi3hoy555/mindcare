# 🧠 Mental Health NLP — Transformer Fine-Tuning System

> Production-grade emotion detection for Arabic/English mental health text.
> Target: **88–92% accuracy** | **85–90% Macro F1**

---

## 📁 File Structure

```
transformer_training/
│
├── config.py           ← All hyperparameters + VRAM presets
├── dataset.py          ← EmotionDataset + Dynamic padding collator
├── model.py            ← EmotionClassifier + Label smoothing loss
├── trainer_utils.py    ← Seeds, early stopping, checkpoints, logging
├── metrics.py          ← Full metrics + confusion matrix + reports
├── train.py            ← Main training loop (run this)
├── evaluate.py         ← Standalone evaluation
├── inference.py        ← Production inference engine
└── requirements.txt
```

---

## ⚡ Quick Start

```bash
cd ai-service/transformer_training

# Install dependencies
pip install -r requirements.txt

# GPU (CUDA 12.1) — run first:
pip install torch==2.2.0+cu121 --index-url https://download.pytorch.org/whl/cu121
```

---

## 🚀 Training Commands

### Phase 1 — Arabic-first (CAMeLBERT)
```bash
# Auto-detect VRAM and set optimal settings
python train.py --model camelbert --vram 8gb --name phase1_camelbert

# Manual settings
python train.py \
    --model camelbert \
    --epochs 5 \
    --lr 2e-5 \
    --batch 16 \
    --accum 2 \
    --fp16 \
    --crisis-threshold 0.35 \
    --name camelbert_run1
```

### Phase 2 — Multilingual (XLM-RoBERTa)
```bash
python train.py \
    --model xlm \
    --vram 16gb \
    --epochs 4 \
    --lr 1e-5 \
    --name xlm_run1
```

### Phase 3 — Resume from checkpoint
```bash
python train.py --model camelbert --resume --name camelbert_run1
```

### Freeze base layers (small dataset)
```bash
python train.py --model camelbert --freeze-layers 6 --epochs 8 --name frozen_run
```

---

## 📊 VRAM Presets

| Preset | Model | Batch | Accum | Eff. Batch | Grad Ckpt |
|--------|-------|-------|-------|------------|-----------|
| `--vram 6gb`  | CAMeLBERT | 8  | 4 | 32 | ✅ Yes |
| `--vram 8gb`  | CAMeLBERT | 16 | 2 | 32 | ❌ No  |
| `--vram 16gb` | XLM-R     | 32 | 1 | 32 | ❌ No  |

```bash
# Legion 5 Pro (8GB VRAM) — recommended:
python train.py --model camelbert --vram 8gb
```

---

## 🔍 Evaluation Commands

```bash
# Evaluate best model on test set
python evaluate.py \
    --model-path checkpoints/camelbert_run1/best_model \
    --split test \
    --crisis-threshold 0.35

# Run error analysis (find misclassified samples)
python evaluate.py \
    --model-path checkpoints/camelbert_run1/best_model \
    --error-analysis

# Lower threshold for higher crisis recall
python evaluate.py \
    --model-path checkpoints/camelbert_run1/best_model \
    --crisis-threshold 0.25
```

---

## 🎯 Inference Examples

```bash
# Single prediction
python inference.py \
    --model-path checkpoints/camelbert_run1/best_model \
    --text "أنا حزين جداً ووحيد"

# Batch from file
python inference.py \
    --model-path checkpoints/camelbert_run1/best_model \
    --batch-file texts.txt

# Auto-tune crisis threshold
python inference.py \
    --model-path checkpoints/camelbert_run1/best_model \
    --tune-threshold \
    --val-path ../datasets/final/val.csv
```

### Python API

```python
from inference import get_engine

# Initialize once at startup
engine = get_engine(
    model_path       = "checkpoints/camelbert_run1/best_model",
    crisis_threshold = 0.35
)

# Single prediction
result = engine.predict("أنا خايف جداً من المستقبل")
print(result)
# {
#   "emotion": "anxious",
#   "confidence": 0.87,
#   "all_scores": {"happy":0.02, "anxious":0.87, "crisis":0.04, ...},
#   "crisis_probability": 0.04,
#   "stress_score": 0.93,
#   "sentiment": "negative",
#   "sentiment_score": -0.65,
#   "crisis_flag": False
# }

# Batch prediction (faster)
results = engine.predict_batch(["text1", "text2", "text3"])
```

### FastAPI Integration

```python
# In ai-service/main.py
from inference import get_engine

engine = None

@app.on_event("startup")
async def startup():
    global engine
    engine = get_engine("checkpoints/camelbert_run1/best_model")

@app.post("/emotion/detect")
async def detect_emotion(req: EmotionRequest):
    return engine.predict(req.text)
```

---

## 📈 TensorBoard

```bash
# Launch TensorBoard
tensorboard --logdir logs/tensorboard

# Open in browser: http://localhost:6006
```

---

## 🎯 Expected Results

| Model | Accuracy | Macro F1 | VRAM | Train Time |
|-------|----------|----------|------|------------|
| CAMeLBERT (5 ep) | 86–90% | 83–88% | 4 GB | ~45 min |
| MARBERTv2 (5 ep) | 85–89% | 82–87% | 4 GB | ~45 min |
| XLM-RoBERTa (4 ep) | 88–92% | 85–90% | 6 GB | ~60 min |
| Ensemble | **90–94%** | **87–92%** | — | — |

---

## ⚠️ Anti-Overfitting Checklist

**Signs of overfitting to watch:**
```
Train loss ↓ but Val loss ↑     → Lower LR or add dropout
Train F1 >> Val F1 (>5% gap)   → Add weight decay, label smoothing
Val loss plateaus early         → Reduce warmup, try larger LR
```

**Solutions in this codebase:**
- ✅ Label smoothing (`--smoothing 0.1`)
- ✅ Dropout (`--dropout 0.2`)
- ✅ Weight decay (0.01)
- ✅ Early stopping (patience=3)
- ✅ Gradient clipping (max_norm=1.0)
- ✅ Separate LR for backbone vs head

---

## 🚨 Crisis Class Special Handling

The crisis class requires **high recall** (catch all real cases) even at the cost of lower precision.

```bash
# Default threshold: 0.35 (catches ~85% of crisis)
# Aggressive threshold: 0.25 (catches ~92% of crisis)

python train.py --crisis-threshold 0.25 --model camelbert

# Auto-tune optimal threshold:
python inference.py \
    --model-path checkpoints/run/best_model \
    --tune-threshold \
    --val-path ../datasets/final/val.csv
```

**Target for crisis class:**
- Recall ≥ 90% (don't miss real cases)
- Precision ≥ 70% (acceptable false positives)

---

## 🔢 Label Schema

| ID | Label | Arabic | Notes |
|----|-------|--------|-------|
| 0 | happy | سعادة | joy, love, gratitude |
| 1 | sad | حزن | grief, loneliness |
| 2 | anxious | قلق | fear, worry, panic |
| 3 | stressed | إجهاد | burnout, overwhelmed |
| 4 | depressed | اكتئاب | hopeless, empty |
| 5 | angry | غضب | frustration, rage |
| 6 | neutral | محايد | calm, okay |
| 7 | crisis | أزمة | suicidal ideation 🚨 |
