# transformer_training/config.py
"""
Central configuration for transformer fine-tuning.
All hyperparameters, paths, and VRAM presets live here.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import json

# ── Paths ──────────────────────────────────────────────────────────────
ROOT         = Path(__file__).parent.parent
DATA_DIR     = ROOT / "datasets" / "final"
CKPT_DIR     = Path(__file__).parent / "checkpoints"
LOG_DIR      = Path(__file__).parent / "logs"
REPORT_DIR   = Path(__file__).parent / "reports"
EXP_DIR      = Path(__file__).parent / "experiments"

for d in [CKPT_DIR, LOG_DIR, REPORT_DIR, EXP_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ── Label Schema ───────────────────────────────────────────────────────
LABELS: dict[str, int] = {
    "happy":     0,
    "sad":       1,
    "anxious":   2,
    "stressed":  3,
    "depressed": 4,
    "angry":     5,
    "neutral":   6,
    "crisis":    7,
}
ID2LABEL     = {v: k for k, v in LABELS.items()}
LABEL_NAMES  = list(LABELS.keys())
NUM_CLASSES  = len(LABELS)

# Critical classes requiring special monitoring
CRITICAL_CLASSES = ["crisis", "depressed", "anxious"]

# ── Model Registry ─────────────────────────────────────────────────────
MODEL_REGISTRY: dict[str, dict] = {
    "camelbert": {
        "hf_name":     "CAMeL-Lab/bert-base-arabic-camelbert-mix",
        "max_len":     128,
        "hidden_size": 768,
        "notes":       "Best for mixed MSA + dialects. Recommended first model.",
        "vram_batch16": 4.2,  # GB
    },
    "marbert": {
        "hf_name":     "UBC-NLP/MARBERTv2",
        "max_len":     128,
        "hidden_size": 768,
        "notes":       "Best for social media Arabic dialects.",
        "vram_batch16": 4.0,
    },
    "arabert": {
        "hf_name":     "aubmindlab/bert-base-arabertv2",
        "max_len":     128,
        "hidden_size": 768,
        "notes":       "Best for MSA formal Arabic.",
        "vram_batch16": 4.0,
    },
    "xlm": {
        "hf_name":     "xlm-roberta-base",
        "max_len":     128,
        "hidden_size": 768,
        "notes":       "Best for mixed Arabic/English. Wider coverage.",
        "vram_batch16": 6.5,
    },
    "deberta": {
        "hf_name":     "microsoft/deberta-v3-base",
        "max_len":     128,
        "hidden_size": 768,
        "notes":       "Highest accuracy ceiling. Needs 8GB+ VRAM.",
        "vram_batch16": 8.5,
    },
}


# ══════════════════════════════════════════════════════════════════════
#  VRAM PRESETS  (for RTX laptop GPU)
# ══════════════════════════════════════════════════════════════════════
VRAM_PRESETS: dict[str, dict] = {
    "6gb": {
        "model":               "camelbert",
        "batch_size":          8,
        "gradient_accumulation": 4,     # effective batch = 32
        "fp16":                True,
        "gradient_checkpointing": True,
        "max_len":             128,
        "notes": "Safe for 6GB — gradient checkpointing saves ~30% VRAM"
    },
    "8gb": {
        "model":               "camelbert",
        "batch_size":          16,
        "gradient_accumulation": 2,     # effective batch = 32
        "fp16":                True,
        "gradient_checkpointing": False,
        "max_len":             128,
        "notes": "Comfortable for 8GB — no gradient checkpointing needed"
    },
    "16gb": {
        "model":               "xlm",
        "batch_size":          32,
        "gradient_accumulation": 1,
        "fp16":                True,
        "gradient_checkpointing": False,
        "max_len":             256,
        "notes": "Full XLM-RoBERTa at 16GB — maximum accuracy"
    },
}


# ══════════════════════════════════════════════════════════════════════
#  TRAINING CONFIG
# ══════════════════════════════════════════════════════════════════════
@dataclass
class TrainingConfig:
    # ── Model ──────────────────────────────────────────────────
    model_key:         str   = "camelbert"
    max_len:           int   = 128

    # ── Data ───────────────────────────────────────────────────
    train_path:        str   = str(DATA_DIR / "train.csv")
    val_path:          str   = str(DATA_DIR / "val.csv")
    test_path:         str   = str(DATA_DIR / "test.csv")
    text_col:          str   = "text"
    label_col:         str   = "label"

    # ── Optimizer ──────────────────────────────────────────────
    learning_rate:     float = 2e-5
    weight_decay:      float = 0.01
    adam_epsilon:      float = 1e-8
    max_grad_norm:     float = 1.0           # gradient clipping

    # ── Schedule ───────────────────────────────────────────────
    num_epochs:        int   = 5
    warmup_ratio:      float = 0.1           # 10% of steps for warmup

    # ── Batch / Accumulation ───────────────────────────────────
    train_batch_size:  int   = 16
    eval_batch_size:   int   = 32
    grad_accum_steps:  int   = 2             # effective batch = 32

    # ── Loss ───────────────────────────────────────────────────
    label_smoothing:   float = 0.1           # prevents overconfidence
    use_class_weights: bool  = True          # handle imbalance
    crisis_weight_mul: float = 3.0           # extra weight for crisis class

    # ── Regularization ─────────────────────────────────────────
    hidden_dropout:    float = 0.1
    attention_dropout: float = 0.1
    classifier_dropout:float = 0.2

    # ── Optimization ───────────────────────────────────────────
    fp16:              bool  = True
    gradient_checkpointing: bool = False
    dataloader_workers:int   = 2

    # ── Early Stopping ─────────────────────────────────────────
    early_stop_patience: int = 3
    early_stop_metric:   str = "val_f1_weighted"  # monitor this
    early_stop_min_delta: float = 0.001

    # ── Checkpointing ──────────────────────────────────────────
    save_best_only:    bool  = True
    checkpoint_dir:    str   = str(CKPT_DIR)
    experiment_name:   str   = "run_01"

    # ── Logging ────────────────────────────────────────────────
    log_every_n_steps: int   = 50
    use_tensorboard:   bool  = True
    log_dir:           str   = str(LOG_DIR)

    # ── Reproducibility ────────────────────────────────────────
    seed:              int   = 42

    # ── Crisis threshold tuning ─────────────────────────────────
    crisis_threshold:  float = 0.35  # lower than 0.5 = higher recall

    def apply_vram_preset(self, vram: str) -> 'TrainingConfig':
        """Apply VRAM-specific settings."""
        preset = VRAM_PRESETS.get(vram)
        if not preset:
            raise ValueError(f"Unknown VRAM preset: {vram}. Choose from {list(VRAM_PRESETS)}")
        self.model_key               = preset["model"]
        self.train_batch_size        = preset["batch_size"]
        self.grad_accum_steps        = preset["gradient_accumulation"]
        self.fp16                    = preset["fp16"]
        self.gradient_checkpointing  = preset["gradient_checkpointing"]
        self.max_len                 = preset["max_len"]
        print(f"  ✅ Applied {vram} VRAM preset: {preset['notes']}")
        return self

    @property
    def model_name(self) -> str:
        return MODEL_REGISTRY[self.model_key]["hf_name"]

    @property
    def effective_batch_size(self) -> int:
        return self.train_batch_size * self.grad_accum_steps

    def save(self, path: str):
        import dataclasses
        with open(path, 'w') as f:
            json.dump(dataclasses.asdict(self), f, indent=2)

    @classmethod
    def load(cls, path: str) -> 'TrainingConfig':
        with open(path) as f:
            data = json.load(f)
        return cls(**data)

    def __repr__(self):
        return (f"TrainingConfig(\n"
                f"  model={self.model_name}\n"
                f"  epochs={self.num_epochs}, lr={self.learning_rate}\n"
                f"  batch={self.train_batch_size} × accum={self.grad_accum_steps}"
                f" = effective_batch={self.effective_batch_size}\n"
                f"  fp16={self.fp16}, grad_ckpt={self.gradient_checkpointing}\n"
                f"  label_smoothing={self.label_smoothing}, crisis_threshold={self.crisis_threshold}\n"
                f")")
