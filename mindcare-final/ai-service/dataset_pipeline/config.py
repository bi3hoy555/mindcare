# dataset_pipeline/config.py
"""
Central configuration for the NLP dataset pipeline.
All paths, labels, dataset names, and hyperparameters live here.
"""

from pathlib import Path

# ── Paths ─────────────────────────────────────────────────────────────
ROOT          = Path(__file__).parent.parent
DATASETS_DIR  = ROOT / "datasets"
RAW_DIR       = DATASETS_DIR / "raw"
PROCESSED_DIR = DATASETS_DIR / "processed"
FINAL_DIR     = DATASETS_DIR / "final"

for d in [RAW_DIR, PROCESSED_DIR, FINAL_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ── Unified Label Schema (8 classes) ──────────────────────────────────
LABELS = {
    "happy":     0,   # joy, happiness, love, gratitude, optimism
    "sad":       1,   # sadness, grief, loneliness, disappointment
    "anxious":   2,   # anxiety, fear, nervousness, worry
    "stressed":  3,   # stress, overwhelmed, burnout, exhaustion
    "depressed": 4,   # depression, hopelessness, emptiness, anhedonia
    "angry":     5,   # anger, frustration, annoyance, rage
    "neutral":   6,   # neutral, calm, indifferent, okay
    "crisis":    7,   # suicidal ideation, self-harm, crisis
}

LABEL_NAMES  = list(LABELS.keys())
NUM_CLASSES  = len(LABELS)

# ── Dataset Sources (HuggingFace + Kaggle) ─────────────────────────────
DATASETS = {

    # ── Emotion Detection ──────────────────────────────────────────────
    "go_emotions": {
        "source":      "huggingface",
        "hf_path":     "google-research-datasets/go_emotions",
        "hf_subset":   "simplified",
        "task":        "emotion",
        "lang":        "en",
        "size":        "58k",
        "why_selected": (
            "Google's GoEmotions is the largest fine-grained emotion dataset "
            "(58k Reddit comments, 27→6 emotions). High inter-annotator agreement (κ=0.64). "
            "Ideal for learning nuanced emotional context."
        ),
    },

    "carer_emotions": {
        "source":      "huggingface",
        "hf_path":     "dair-ai/emotion",
        "task":        "emotion",
        "lang":        "en",
        "size":        "20k",
        "why_selected": (
            "Twitter-based emotion dataset (6 classes). "
            "Highly balanced, widely used as benchmark. "
            "Fast to download and clean."
        ),
    },

    # ── Stress / Anxiety ───────────────────────────────────────────────
    "dreaddit": {
        "source":      "huggingface",
        "hf_path":     "dreaddit",
        "task":        "stress",
        "lang":        "en",
        "size":        "3.5k",
        "why_selected": (
            "Gold-standard Reddit stress dataset with human annotations. "
            "Covers 5 different stressful life domains "
            "(PTSD, relationships, financial, etc.). "
            "Essential for real-world stress detection."
        ),
    },

    "mental_health_reddit": {
        "source":      "huggingface",
        "hf_path":     "mrjunos/depression-suicidal-mental_health",
        "task":        "mental_health",
        "lang":        "en",
        "size":        "50k+",
        "why_selected": (
            "Large Reddit mental health corpus covering depression, "
            "anxiety, PTSD, bipolar. Multi-label friendly. "
            "Represents realistic user-generated mental health content."
        ),
    },

    # ── Depression ─────────────────────────────────────────────────────
    "dep_severity": {
        "source":      "huggingface",
        "hf_path":     "chiapudding/depresion_severity",
        "task":        "depression",
        "lang":        "en",
        "size":        "3k",
        "why_selected": (
            "Depression severity levels (minimal/mild/moderate/severe) "
            "aligned with PHQ-9 scale — perfectly matches our assessment module. "
            "Enables joint text+score prediction."
        ),
    },

    "twitter_depression": {
        "source":      "huggingface",
        "hf_path":     "Navya05/Depression_Detection",
        "task":        "depression",
        "lang":        "en",
        "size":        "10k",
        "why_selected": (
            "Twitter depression detection with binary labels. "
            "Social media language patterns for depression. "
            "Complements clinical datasets."
        ),
    },

    # ── Crisis / Suicidal Risk ─────────────────────────────────────────
    "suicide_watch": {
        "source":      "huggingface",
        "hf_path":     "vibhorag101/suicide_prediction_dataset_psy",
        "task":        "crisis",
        "lang":        "en",
        "size":        "30k",
        "why_selected": (
            "Largest public suicide ideation dataset from Reddit r/SuicideWatch. "
            "Binary: suicide/non-suicide. Critical for crisis detection. "
            "MUST be handled with extreme care in training."
        ),
    },

    "clp_2019_risk": {
        "source":      "huggingface",
        "hf_path":     "qanastek/DFKI-MLT-SuicideRiskLevels",
        "task":        "crisis",
        "lang":        "en",
        "size":        "500+",
        "why_selected": (
            "CLPsych 2019 gold standard — 4-level suicide risk (a/b/c/d). "
            "Expert-annotated, clinical quality. "
            "Small but extremely high quality for crisis tier detection."
        ),
    },

    # ── Arabic Datasets ────────────────────────────────────────────────
    "arabic_sentiment": {
        "source":      "huggingface",
        "hf_path":     "ajgt_twitter_ar",
        "task":        "sentiment",
        "lang":        "ar",
        "size":        "1.8k",
        "why_selected": (
            "Arabic Twitter sentiment (positive/negative). "
            "Modern Standard Arabic + Egyptian dialect. "
            "Good starting point for Arabic emotion mapping."
        ),
    },

    "arabic_emotion": {
        "source":      "huggingface",
        "hf_path":     "saeedkhalifa/arabic_emotion_dataset",
        "task":        "emotion",
        "lang":        "ar",
        "size":        "10k",
        "why_selected": (
            "Dedicated Arabic emotion dataset with 8 emotion classes. "
            "MSA + dialects. Directly maps to our label schema. "
            "Rare resource — essential for Arabic support."
        ),
    },

    "arabic_health": {
        "source":      "huggingface",
        "hf_path":     "arabic_mental_health",
        "task":        "mental_health",
        "lang":        "ar",
        "size":        "5k",
        "why_selected": (
            "Arabic mental health social media posts. "
            "Covers depression and anxiety in Arabic. "
            "Crucial for our Arabic-first platform."
        ),
    },
}

# ── Train/Val/Test Split ───────────────────────────────────────────────
SPLIT = {"train": 0.80, "val": 0.10, "test": 0.10}

# ── Augmentation targets (samples per class) ──────────────────────────
MIN_SAMPLES_PER_CLASS = 2000   # augment minority classes up to this
MAX_SAMPLES_PER_CLASS = 8000   # cap majority classes at this

# ── Text limits ────────────────────────────────────────────────────────
MIN_TEXT_LENGTH = 10    # characters
MAX_TEXT_LENGTH = 512   # tokens (transformer limit)

# ── Random seed ────────────────────────────────────────────────────────
SEED = 42
