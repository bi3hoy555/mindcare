# dataset_pipeline/label_mapper.py
"""
Maps ALL labels from ALL datasets → unified 8-class schema.

Why this matters for transformer accuracy:
  - Inconsistent labels = noisy gradients = lower accuracy
  - Merging "fear" and "worry" into "anxious" teaches
    the model the clinical concept, not just the word
  - Mapping depression symptoms correctly avoids
    confusion with general "sadness"
"""

from config import LABELS

# ══════════════════════════════════════════════════════════
#  MASTER LABEL MAP  (source_label → unified_label)
# ══════════════════════════════════════════════════════════

MASTER_MAP: dict[str, str] = {

    # ── GoEmotions (27 classes → 8) ───────────────────────
    "admiration":    "happy",
    "amusement":     "happy",
    "excitement":    "happy",
    "joy":           "happy",
    "love":          "happy",
    "optimism":      "happy",
    "pride":         "happy",
    "relief":        "happy",
    "gratitude":     "happy",
    "caring":        "happy",

    "disappointment": "sad",
    "embarrassment":  "sad",
    "grief":          "sad",
    "remorse":        "sad",
    "sadness":        "sad",
    "loneliness":     "sad",

    "anxiety":        "anxious",
    "fear":           "anxious",
    "nervousness":    "anxious",
    "worry":          "anxious",

    "annoyance":      "angry",
    "anger":          "angry",
    "disapproval":    "angry",
    "disgust":        "angry",

    "neutral":        "neutral",
    "confusion":      "neutral",
    "curiosity":      "neutral",
    "realization":    "neutral",
    "surprise":       "neutral",
    "desire":         "neutral",

    # ── CARER / dair-ai/emotion (6 classes) ───────────────
    "joy":            "happy",
    "fear":           "anxious",
    "anger":          "angry",
    "sadness":        "sad",
    "love":           "happy",
    "surprise":       "neutral",

    # ── ISEAR (7 classes) ──────────────────────────────────
    "guilt":          "sad",
    "shame":          "sad",
    "disgust":        "angry",

    # ── Dreaddit (stress/no-stress) ────────────────────────
    "stressed":       "stressed",
    "stress":         "stressed",
    "no stress":      "neutral",
    "not stressed":   "neutral",
    "1":              "stressed",   # binary label 1 = stressed
    "0":              "neutral",    # binary label 0 = not stressed

    # ── Depression datasets ────────────────────────────────
    "depression":     "depressed",
    "depressed":      "depressed",
    "minimal":        "neutral",    # PHQ-9 minimal → neutral
    "mild":           "sad",        # PHQ-9 mild → sad
    "moderate":       "depressed",  # PHQ-9 moderate → depressed
    "severe":         "depressed",  # PHQ-9 severe → depressed
    "not depressed":  "neutral",

    # ── Mental health Reddit (multi-class) ─────────────────
    "ptsd":           "stressed",
    "bipolar":        "depressed",
    "schizophrenia":  "neutral",    # out of scope → neutral
    "adhd":           "neutral",
    "autism":         "neutral",

    # ── Crisis / Suicide watch ─────────────────────────────
    "suicide":        "crisis",
    "suicidal":       "crisis",
    "crisis":         "crisis",
    "risk":           "crisis",
    "a":              "crisis",     # CLPsych risk level a (highest)
    "b":              "crisis",     # CLPsych risk level b
    "c":              "stressed",   # CLPsych level c (moderate)
    "d":              "neutral",    # CLPsych level d (no risk)
    "no risk":        "neutral",

    # ── Arabic sentiment → broader ─────────────────────────
    "positive":       "happy",
    "negative":       "sad",
    "مبسوط":          "happy",
    "فرحان":          "happy",
    "حزين":           "sad",
    "خايف":           "anxious",
    "متوتر":          "stressed",
    "غاضب":           "angry",
    "محايد":          "neutral",
    "يأس":            "depressed",

    # ── Numeric labels (some datasets use integers) ─────────
    "0":              "neutral",
    "1":              "happy",
    "2":              "sad",
    "3":              "angry",
    "4":              "anxious",
    "5":              "depressed",
    "6":              "stressed",
    "7":              "crisis",
}


def map_label(raw_label: str | int | list, dataset_name: str = "") -> str | None:
    """
    Convert any raw label to unified schema.

    Args:
        raw_label:    original label (str, int, or list for multi-label)
        dataset_name: source dataset (for context-specific logic)

    Returns:
        unified label string, or None if unmappable (will be dropped)
    """
    if raw_label is None:
        return None

    # Handle list (multi-label — take highest priority)
    if isinstance(raw_label, list):
        mapped = [map_label(l, dataset_name) for l in raw_label]
        # Priority: crisis > depressed > anxious > stressed > sad > angry > happy > neutral
        priority = ["crisis","depressed","anxious","stressed","sad","angry","happy","neutral"]
        for p in priority:
            if p in mapped:
                return p
        return None

    label = str(raw_label).lower().strip()

    # Direct lookup
    if label in MASTER_MAP:
        return MASTER_MAP[label]

    # Substring matching for compound labels
    for key, val in MASTER_MAP.items():
        if key in label and len(key) > 3:
            return val

    return None   # will be dropped during pipeline


def validate_label_coverage(labels: list[str]) -> dict:
    """
    Check what % of labels in a list are mappable.
    Use this to audit a dataset before processing.
    """
    mapped   = [map_label(l) for l in labels]
    total    = len(labels)
    coverage = sum(1 for m in mapped if m is not None)

    distribution = {}
    for m in mapped:
        if m:
            distribution[m] = distribution.get(m, 0) + 1

    return {
        "total":        total,
        "mapped":       coverage,
        "dropped":      total - coverage,
        "coverage_pct": round(coverage / total * 100, 1),
        "distribution": dict(sorted(distribution.items(), key=lambda x: -x[1])),
    }


if __name__ == "__main__":
    # Quick test
    tests = [
        ("joy",        "carer"),
        ("suicide",    "suicide_watch"),
        ("1",          "dreaddit"),
        ("moderate",   "dep_severity"),
        (["joy","fear"],"go_emotions"),
        ("حزين",        "arabic"),
        ("unknown_xyz", "test"),
    ]
    print("\n── Label Mapper Test ──")
    for raw, ds in tests:
        result = map_label(raw, ds)
        print(f"  {str(raw):<20} ({ds:<15}) → {result}")
