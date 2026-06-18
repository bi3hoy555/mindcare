# dataset_pipeline/augmentation.py
"""
Safe data augmentation for mental health NLP.

⚠️  Mental Health Augmentation Rules:
────────────────────────────────────────────────────────────
1. NEVER change the clinical meaning of a sentence
   - "I want to die" must NEVER become "I want to live"
   - Synonym replacement must respect emotional valence

2. NEVER augment crisis (class 7) — it's too sensitive
   - False augmentation could create dangerous training samples

3. ONLY augment minority classes to reach MIN_SAMPLES target
   - Do NOT oversample majority classes (causes overfitting)

4. Augmentation probability per sample: max 30%
   - Avoid making augmented data dominant

Techniques used (from least to most aggressive):
  1. Synonym replacement (safest)
  2. Random word insertion (low risk)
  3. Random word deletion (moderate)
  4. Sentence template filling (controlled)
"""

import random
import re
from copy import deepcopy
from config import SEED, MIN_SAMPLES_PER_CLASS

random.seed(SEED)

# ══════════════════════════════════════════════════════════════
#  EMOTION-SAFE SYNONYM BANKS
#  (manually curated to preserve emotional valence)
# ══════════════════════════════════════════════════════════════

SYNONYMS_EN: dict[str, list[str]] = {
    # Happy synonyms
    "happy":      ["joyful", "glad", "content", "pleased", "delighted"],
    "excited":    ["thrilled", "enthusiastic", "eager", "pumped"],
    "love":       ["adore", "cherish", "care deeply about"],
    "wonderful":  ["amazing", "fantastic", "great", "terrific"],
    "grateful":   ["thankful", "appreciative", "blessed"],

    # Sad synonyms
    "sad":        ["unhappy", "heartbroken", "down", "miserable", "gloomy"],
    "lonely":     ["isolated", "alone", "solitary", "abandoned"],
    "crying":     ["weeping", "sobbing", "in tears"],
    "hurt":       ["pained", "wounded", "aching", "broken"],
    "hopeless":   ["desperate", "despairing", "without hope"],

    # Anxious synonyms
    "anxious":    ["worried", "nervous", "apprehensive", "uneasy"],
    "scared":     ["afraid", "frightened", "fearful", "terrified"],
    "worry":      ["concern", "fret", "dread", "fear"],
    "panic":      ["alarm", "terror", "dread"],

    # Stressed synonyms
    "stressed":   ["overwhelmed", "pressured", "burdened", "overloaded"],
    "tired":      ["exhausted", "drained", "fatigued", "worn out"],
    "burnout":    ["exhaustion", "depletion", "breakdown"],

    # Depressed synonyms
    "depressed":  ["low", "down", "blue", "melancholic"],
    "empty":      ["hollow", "void", "numb", "lifeless"],
    "worthless":  ["useless", "insignificant", "meaningless"],

    # Angry synonyms
    "angry":      ["furious", "irate", "enraged", "mad", "livid"],
    "frustrated": ["irritated", "annoyed", "aggravated"],
    "hate":       ["despise", "loathe", "detest", "resent"],
}

SYNONYMS_AR: dict[str, list[str]] = {
    # Happy synonyms (Arabic)
    "سعيد":      ["مبسوط", "فرحان", "مسرور", "راضي"],
    "فرحان":     ["مبسوط", "سعيد", "مسرور", "بهجة"],
    "جميل":      ["رائع", "حلو", "ممتاز", "بديع"],
    "ممتاز":     ["رائع", "جيد جداً", "ممتاز", "عالي"],
    "أحب":       ["أعشق", "أهوى", "أقدر"],

    # Sad synonyms (Arabic)
    "حزين":      ["زهقان", "مكتئب", "تعبان", "منكسر"],
    "تعبان":     ["منهك", "مجهد", "محبط", "مرهق"],
    "وحيد":      ["منعزل", "مهجور", "بمفردي"],
    "بكاء":      ["دموع", "نحيب", "بكي"],

    # Anxious synonyms (Arabic)
    "قلقان":     ["متوتر", "خايف", "مضطرب", "وجل"],
    "خايف":      ["قلقان", "مرعوب", "فزعان"],
    "توتر":      ["قلق", "اضطراب", "خوف"],

    # Stressed synonyms (Arabic)
    "مضغوط":     ["متضايق", "مرهق", "مجهد"],
    "مرهق":      ["تعبان", "منهك", "مضغوط"],
    "ضغط":       ["إجهاد", "توتر", "عبء"],

    # Depressed (Arabic)
    "مكتئب":     ["حزين", "يائس", "محبط"],
    "يأس":       ["إحباط", "قنوط", "انهيار"],

    # Angry (Arabic)
    "غاضب":      ["زعلان", "متضايق", "مستاء", "ثائر"],
    "زعلان":     ["غاضب", "متضايق", "مستاء"],
}


def replace_synonyms(text: str, lang: str = 'en', n: int = 2) -> str:
    """
    Replace n random words with synonyms.
    Preserves emotional meaning by using curated synonym banks.
    """
    bank = SYNONYMS_AR if lang == 'ar' else SYNONYMS_EN
    words = text.split()
    replaced = 0

    indices = list(range(len(words)))
    random.shuffle(indices)

    for i in indices:
        if replaced >= n:
            break
        word = words[i].lower().strip('.,!?؟،')
        if word in bank:
            words[i] = random.choice(bank[word])
            replaced += 1

    return ' '.join(words)


def random_deletion(text: str, p: float = 0.10) -> str:
    """
    Randomly delete words with probability p.
    Safe: p max 0.10 to preserve sentence meaning.
    """
    words = text.split()
    if len(words) <= 4:   # too short to delete
        return text

    result = [w for w in words if random.random() > p]
    return ' '.join(result) if result else text


def random_insertion(text: str, lang: str = 'en', n: int = 1) -> str:
    """
    Insert synonyms of random existing words at random positions.
    """
    bank  = SYNONYMS_AR if lang == 'ar' else SYNONYMS_EN
    words = text.split()

    for _ in range(n):
        # Find a word that has synonyms
        candidates = [w.lower().strip('.,!?؟،') for w in words if w.lower() in bank]
        if not candidates:
            break
        chosen = random.choice(candidates)
        synonym = random.choice(bank[chosen])
        pos = random.randint(0, len(words))
        words.insert(pos, synonym)

    return ' '.join(words)


# ── Controlled templates for minority classes ─────────────────────────

TEMPLATES_EN = {
    "depressed": [
        "I feel {adj} and {adj2}, like nothing will ever get better.",
        "Every day feels {adj}, I can't seem to find any {noun}.",
        "I'm so {adj}, I don't see the {noun} anymore.",
    ],
    "anxious": [
        "I keep {verb} about {topic}, my heart won't stop racing.",
        "The thought of {topic} makes me feel {adj} and {adj2}.",
        "I can't stop {verb} about what might happen with {topic}.",
    ],
    "crisis": [],   # NEVER generate crisis templates
}

TEMPLATE_FILLS_EN = {
    "adj":   ["empty", "hopeless", "numb", "lost", "broken", "worthless"],
    "adj2":  ["exhausted", "alone", "disconnected", "trapped", "invisible"],
    "noun":  ["joy", "purpose", "hope", "meaning", "energy", "motivation"],
    "verb":  ["worrying", "thinking", "stressing", "obsessing"],
    "topic": ["work", "relationships", "the future", "mistakes", "expectations"],
}


def fill_template(template: str, fills: dict) -> str:
    result = template
    for key, options in fills.items():
        result = result.replace(f'{{{key}}}', random.choice(options))
    return result


def augment_sample(text: str, label: str, lang: str = 'en') -> list[str]:
    """
    Generate augmented versions of a single text sample.

    Rules:
    - 'crisis' class: NO augmentation (too risky)
    - All others: up to 3 variations using different techniques
    """
    if label == 'crisis':
        return []   # NEVER augment crisis

    augmented = []

    # Technique 1: Synonym replacement (2 words)
    aug1 = replace_synonyms(text, lang=lang, n=2)
    if aug1 != text:
        augmented.append(aug1)

    # Technique 2: Synonym replacement (1 word) + random insertion
    aug2 = replace_synonyms(text, lang=lang, n=1)
    aug2 = random_insertion(aug2, lang=lang, n=1)
    if aug2 != text:
        augmented.append(aug2)

    # Technique 3: Mild random deletion
    aug3 = random_deletion(text, p=0.08)
    if aug3 != text and len(aug3) >= 10:
        augmented.append(aug3)

    return list(set(augmented))   # deduplicate


def augment_dataframe(df, label_col: str = 'label',
                      text_col: str = 'text',
                      lang_col: str = 'lang') -> 'pd.DataFrame':
    """
    Augment minority classes in a DataFrame to reach MIN_SAMPLES_PER_CLASS.
    Returns the augmented rows (NOT the original — append separately).
    """
    import pandas as pd

    augmented_rows = []
    counts = df[label_col].value_counts()

    for label, count in counts.items():
        if label == 'crisis':
            continue  # skip crisis augmentation

        if count >= MIN_SAMPLES_PER_CLASS:
            continue  # already enough samples

        needed  = MIN_SAMPLES_PER_CLASS - count
        subset  = df[df[label_col] == label].copy()
        generated = 0

        while generated < needed:
            row = subset.sample(1).iloc[0]
            text = row[text_col]
            lang = row[lang_col] if lang_col in row.index else 'en'
            new_texts = augment_sample(text, label, lang)

            for t in new_texts:
                if generated >= needed:
                    break
                augmented_rows.append({
                    text_col:  t,
                    label_col: label,
                    lang_col:  lang,
                    'augmented': True,
                })
                generated += 1

    if not augmented_rows:
        return pd.DataFrame(columns=df.columns)

    result = pd.DataFrame(augmented_rows)
    # Ensure all columns match
    for col in df.columns:
        if col not in result.columns:
            result[col] = None

    print(f"  ✅ Generated {len(result)} augmented samples for minority classes")
    return result


if __name__ == "__main__":
    print("── Augmentation Test ──\n")
    sample_en = "I feel so sad and alone, nobody cares about me"
    sample_ar = "أنا حزين جداً ووحيد ما في أحد يهتم فيني"

    print(f"Original EN: {sample_en}")
    for i, aug in enumerate(augment_sample(sample_en, 'sad', 'en')):
        print(f"  Aug {i+1}: {aug}")

    print(f"\nOriginal AR: {sample_ar}")
    for i, aug in enumerate(augment_sample(sample_ar, 'sad', 'ar')):
        print(f"  Aug {i+1}: {aug}")

    print("\nCrisis (should produce nothing):")
    print(f"  {augment_sample('I want to end my life', 'crisis', 'en')}")
