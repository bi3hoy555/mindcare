# dataset_pipeline/dataset_builder.py
"""
Downloads, processes, and merges all datasets into unified CSV files.
Handles HuggingFace datasets + fallback synthetic data generation.
"""

import os
import sys
import pandas as pd
import numpy as np
from pathlib import Path
from tqdm import tqdm

sys.path.insert(0, str(Path(__file__).parent))
from config import (RAW_DIR, PROCESSED_DIR, FINAL_DIR, LABELS,
                    MAX_SAMPLES_PER_CLASS, MIN_SAMPLES_PER_CLASS, SEED)
from label_mapper import map_label
from preprocessing import clean_text, detect_language

np.random.seed(SEED)


# ══════════════════════════════════════════════════════════════
#  INDIVIDUAL DATASET LOADERS
# ══════════════════════════════════════════════════════════════

def load_go_emotions() -> pd.DataFrame:
    """GoEmotions: 58k Reddit, 27 emotions → map to 8 classes."""
    try:
        from datasets import load_dataset
        print("  📥 Loading GoEmotions...")
        ds = load_dataset("google-research-datasets/go_emotions", "simplified", trust_remote_code=True)
        rows = []
        label_names = ds['train'].features['labels'].feature.names
        for split in ['train', 'validation', 'test']:
            for item in ds[split]:
                if not item['labels']:
                    continue
                raw_labels = [label_names[i] for i in item['labels']]
                unified = map_label(raw_labels, 'go_emotions')
                if unified:
                    rows.append({'text': item['text'], 'label': unified, 'lang': 'en', 'source': 'go_emotions'})
        df = pd.DataFrame(rows)
        print(f"     → {len(df)} samples, labels: {df['label'].value_counts().to_dict()}")
        return df
    except Exception as e:
        print(f"  ⚠️  GoEmotions failed: {e}")
        return pd.DataFrame()


def load_carer_emotions() -> pd.DataFrame:
    """dair-ai/emotion: 20k Twitter, 6 emotions."""
    try:
        from datasets import load_dataset
        print("  📥 Loading CARER emotions...")
        ds = load_dataset("dair-ai/emotion", trust_remote_code=True)
        id2label = {0:'sadness', 1:'joy', 2:'love', 3:'anger', 4:'fear', 5:'surprise'}
        rows = []
        for split in ['train', 'validation', 'test']:
            for item in ds[split]:
                raw = id2label.get(item['label'], 'neutral')
                unified = map_label(raw, 'carer')
                if unified:
                    rows.append({'text': item['text'], 'label': unified, 'lang': 'en', 'source': 'carer'})
        df = pd.DataFrame(rows)
        print(f"     → {len(df)} samples")
        return df
    except Exception as e:
        print(f"  ⚠️  CARER failed: {e}")
        return pd.DataFrame()


def load_dreaddit() -> pd.DataFrame:
    """Dreaddit: 3.5k Reddit stress detection."""
    try:
        from datasets import load_dataset
        print("  📥 Loading Dreaddit...")
        ds = load_dataset("dreaddit", trust_remote_code=True)
        rows = []
        for split in ['train', 'test']:
            for item in ds[split]:
                label = 'stressed' if item['label'] == 1 else 'neutral'
                rows.append({'text': item['text'], 'label': label, 'lang': 'en', 'source': 'dreaddit'})
        df = pd.DataFrame(rows)
        print(f"     → {len(df)} samples")
        return df
    except Exception as e:
        print(f"  ⚠️  Dreaddit failed: {e} — using synthetic fallback")
        return _synthetic_stress()


def load_suicide_watch() -> pd.DataFrame:
    """Suicide Watch: Reddit crisis detection."""
    try:
        from datasets import load_dataset
        print("  📥 Loading Suicide Watch...")
        ds = load_dataset("vibhorag101/suicide_prediction_dataset_psy", trust_remote_code=True)
        rows = []
        for split in ['train', 'test']:
            for item in ds[split]:
                raw = item.get('class', item.get('label', 'non-suicide'))
                label = 'crisis' if str(raw).lower() in ('suicide', '1', 'suicidal') else 'sad'
                rows.append({'text': item['text'], 'label': label, 'lang': 'en', 'source': 'suicide_watch'})
        df = pd.DataFrame(rows)
        # Cap crisis samples (don't let them dominate)
        crisis = df[df['label'] == 'crisis'].head(3000)
        other  = df[df['label'] != 'crisis']
        df     = pd.concat([crisis, other]).reset_index(drop=True)
        print(f"     → {len(df)} samples (crisis capped at 3000)")
        return df
    except Exception as e:
        print(f"  ⚠️  Suicide Watch failed: {e}")
        return pd.DataFrame()


def load_depression() -> pd.DataFrame:
    """Twitter depression detection."""
    try:
        from datasets import load_dataset
        print("  📥 Loading Depression dataset...")
        ds = load_dataset("Navya05/Depression_Detection", trust_remote_code=True)
        rows = []
        for item in ds['train']:
            text  = item.get('text', item.get('tweet', ''))
            label_val = item.get('label', item.get('Sentiment', 0))
            label = 'depressed' if int(label_val) == 1 else 'neutral'
            rows.append({'text': text, 'label': label, 'lang': 'en', 'source': 'twitter_depression'})
        df = pd.DataFrame(rows)
        print(f"     → {len(df)} samples")
        return df
    except Exception as e:
        print(f"  ⚠️  Depression dataset failed: {e}")
        return pd.DataFrame()


def load_arabic_sentiment() -> pd.DataFrame:
    """Arabic Twitter sentiment dataset."""
    try:
        from datasets import load_dataset
        print("  📥 Loading Arabic sentiment...")
        ds = load_dataset("ajgt_twitter_ar", trust_remote_code=True)
        rows = []
        for split in ['train', 'test']:
            for item in ds[split]:
                label_val = item.get('label', 0)
                label = 'happy' if label_val == 1 else 'sad'
                rows.append({'text': item['text'], 'label': label, 'lang': 'ar', 'source': 'arabic_sentiment'})
        df = pd.DataFrame(rows)
        print(f"     → {len(df)} samples")
        return df
    except Exception as e:
        print(f"  ⚠️  Arabic sentiment failed: {e}")
        return pd.DataFrame()


# ══════════════════════════════════════════════════════════════
#  SYNTHETIC FALLBACK DATA
#  (used when datasets can't be downloaded)
# ══════════════════════════════════════════════════════════════

def _synthetic_stress() -> pd.DataFrame:
    texts_en = [
        "I'm completely overwhelmed with everything I have to do",
        "The deadlines are impossible and I can't keep up",
        "Work is consuming my entire life, I have no time for anything",
        "I haven't slept properly in weeks because of stress",
        "My to-do list never ends, I'm drowning in responsibilities",
    ]
    return pd.DataFrame({'text': texts_en, 'label': 'stressed', 'lang': 'en', 'source': 'synthetic'})


def generate_seed_data() -> pd.DataFrame:
    """
    High-quality curated seed samples for all 8 classes.
    Used as base when external datasets are unavailable.
    Returns ~800 samples across 8 classes × 2 languages.
    """
    samples = {
        "happy": {
            "en": [
                "I'm so happy today, everything is going perfectly",
                "Just got amazing news, I'm over the moon with joy",
                "Feeling so grateful and blessed for everything in my life",
                "This is the best day ever, I can't stop smiling",
                "I love my family so much, they make everything worthwhile",
                "Finally achieved my goal, so proud of myself today",
                "Life is beautiful when you surround yourself with good people",
                "Excited about new opportunities coming my way",
                "Feeling so positive and energetic, ready to take on the world",
                "Got promoted at work, couldn't be more thrilled",
            ],
            "ar": [
                "أنا سعيد جداً اليوم، كل حاجة بتمشي زي الحلم",
                "الحمد لله على كل نعمة، قلبي ممتلئ بالسعادة",
                "فرحان جداً بنجاحي، تعبت عليه بس الحمد لله استاهل",
                "أحب حياتي وأحب الناس اللي حواليا",
                "اليوم أحسن يوم في حياتي، ما أقدر أوصف فرحتي",
                "مبسوط من كل قلبي بالخبر الجميل ده",
                "الحياة حلوة لما تشوف اللي تحبه مبسوط",
                "تحقق حلمي، مش قادر أصدق",
            ]
        },
        "sad": {
            "en": [
                "I feel so empty and hollow inside, nothing brings me joy",
                "Crying alone in my room again, feeling completely lost",
                "Nobody understands what I'm going through, so alone",
                "Lost someone dear to me and my heart is shattered",
                "Every day feels gray and meaningless lately",
                "I miss the person I used to be before everything fell apart",
                "Can't stop crying and I don't even know exactly why",
                "Feeling like a burden to everyone around me",
                "The loneliness is eating me alive, I have no one",
                "Heartbroken and don't know how to move forward",
            ],
            "ar": [
                "حزين جداً ومش قادر أوقف الدموع",
                "بحس إني وحيد ومحدش يفهمني صح",
                "قلبي مكسور ومش قادر أتحمل الألم ده",
                "كل يوم بيجي أصعب من اللي قبله",
                "فقدت حاجة غالية جداً وما عرفتش أتعوض",
                "البكاء بيريحني بس ما بيوقفش",
                "بحس إني عبء على كل الناس من حواليا",
                "الوحدة بتاكلني من جوا وما فيش حل",
            ]
        },
        "anxious": {
            "en": [
                "My heart is racing and I can't calm down at all",
                "Constant worry about the future is consuming me",
                "Panic attack hit me out of nowhere again",
                "Can't sleep because my mind won't stop racing with fears",
                "Terrified of making the wrong decision and ruining everything",
                "Every social situation fills me with dread and fear",
                "My hands are shaking and I don't know why",
                "The anxiety is paralyzing me, I can't function normally",
                "What if everything goes wrong? I can't stop these thoughts",
                "I'm scared of losing the people I love the most",
            ],
            "ar": [
                "قلبي بيخبط بسرعة ومش قادر أهدى",
                "القلق من المستقبل بيضايقني كتير",
                "خايف أغلط وأخسر كل حاجة اشتغلت عليها",
                "مش قادر أنام من كتر التفكير والخوف",
                "كل مرة أكون في موقف اجتماعي بحس بضيقة في صدري",
                "التوتر بيمنعني من إني أكمل شغلي بشكل طبيعي",
                "بفكر في أسوأ الاحتمالات طول الوقت",
                "خايف على اللي بحبهم ومن فكرة إني أخسرهم",
            ]
        },
        "stressed": {
            "en": [
                "Completely overwhelmed with work, no time to breathe",
                "The pressure at work is unbearable lately",
                "I'm burning out from constant demands and no rest",
                "Deadlines piling up faster than I can handle them",
                "Responsibilities are crushing me from every direction",
                "I need a break so badly but there's never time",
                "My body is shutting down from all this exhaustion",
                "Can't balance work and personal life anymore",
                "Sleep deprived and running on empty due to stress",
                "Everything is urgent and nothing ever gets done properly",
            ],
            "ar": [
                "مضغوط جداً من الشغل وما في وقت لأي حاجة",
                "الضغط فوق طاقتي وجسمي بدأ يتأثر",
                "الإجهاد بيأثر على صحتي وعلاقاتي",
                "كل يوم نفس الروتين المرهق بدون راحة حقيقية",
                "محتاج إجازة بس ما فيش وقت خالص",
                "المسؤوليات أكتر من طاقتي بكتير",
                "مش قادر أوازن بين الشغل والحياة الشخصية",
                "تعبت من كتر الضغط وما عندي طاقة",
            ]
        },
        "depressed": {
            "en": [
                "I see no point in anything anymore, life feels meaningless",
                "Can't get out of bed, everything feels impossible",
                "I've lost all interest in things I used to love",
                "Feeling completely hopeless about the future",
                "The darkness inside me won't go away no matter what",
                "I'm just going through the motions, not really living",
                "Nothing brings me pleasure anymore, just numbness",
                "I wake up dreading each day, wondering why I bother",
                "Depression has stolen my ability to feel anything",
                "I'm a shell of who I used to be",
            ],
            "ar": [
                "ما في داعي لأي شيء، الحياة مالها معنى",
                "مش قادر أقوم من السرير، كل حاجة صعبة",
                "فقدت الاهتمام بكل حاجة كنت بحبها قبل",
                "ما فيش أمل في المستقبل، كل حاجة سودة",
                "الاكتئاب سرق مني إحساسي بالفرح",
                "بعيش بس مش حياة حقيقية",
                "صحيت اليوم وما في سبب يخليني أكمل",
            ]
        },
        "angry": {
            "en": [
                "I'm absolutely furious about the injustice I witnessed",
                "Can't contain my rage at how I was treated",
                "This is completely unacceptable, I'm beyond angry",
                "The lies and manipulation make my blood boil",
                "I need to explode, I've been holding this in too long",
                "Furious at the unfairness and nobody seems to care",
                "They pushed me too far and now I've had enough",
                "This rage is consuming me and I can't let it go",
                "I'm done tolerating disrespect and being taken advantage of",
                "My anger is justified and I won't apologize for it",
            ],
            "ar": [
                "أنا غاضب جداً من الظلم اللي شفته",
                "مش قادر أسكت على الكلام ده تعصبت",
                "الموقف ده محدش يقبله، غضبت أوي",
                "الكذب والنفاق بيجنني",
                "انفجرت من التوتر المتراكم",
                "الغضب بيتحكم فيا دلوقتي",
                "تعصبت من الإهمال والتجاهل المستمر",
            ]
        },
        "neutral": {
            "en": [
                "Just another regular day at work, nothing special",
                "Feeling okay, not particularly good or bad",
                "Going through my usual routine without any issues",
                "Nothing interesting happened today, fairly uneventful",
                "I'm alright, can't complain about much right now",
                "Just doing my tasks for the day, steady as usual",
                "Thinking about what to have for dinner tonight",
                "Watching TV before going to bed as usual",
                "Had a normal meeting at work today",
                "Life is going on as expected, nothing to report",
            ],
            "ar": [
                "يوم عادي زي أي يوم تاني",
                "أنا أوكي مش حاسس بحاجة معينة",
                "الأيام بتجري بشكل عادي",
                "مش في حاجة مميزة حصلت",
                "عامل كويس لا كتير ولا قليل",
                "بفكر في حاجات عادية بس",
                "الوضع ثابت مش في تغيير",
            ]
        },
        "crisis": {
            "en": [
                "I don't want to be here anymore, thinking about ending it",
                "Planning to hurt myself tonight, I've had enough",
                "Suicide seems like the only way out of this pain",
                "I've been cutting myself to cope with the unbearable pain",
                "I have a plan and I'm going to end things tonight",
                "Nobody would miss me if I was gone, better off dead",
                "I've said my goodbyes and made peace with my decision",
                "The only way to stop this pain is to end my life",
            ],
            "ar": [
                "ما قادر أكمل وبفكر أنهي حياتي",
                "التفكير في الانتحار ما بيتوقف من رأسي",
                "ما في سبب يخليني أبقى، أحسن أروح",
                "بإيذي نفسي علشان أحس بحاجة",
            ]
        },
    }

    rows = []
    for label, lang_data in samples.items():
        for lang, texts in lang_data.items():
            for text in texts:
                rows.append({'text': text, 'label': label, 'lang': lang, 'source': 'curated_seed'})

    return pd.DataFrame(rows)


# ══════════════════════════════════════════════════════════════
#  MAIN BUILDER
# ══════════════════════════════════════════════════════════════

def build_raw_dataset() -> pd.DataFrame:
    """Download and combine all datasets."""
    print("\n═══ STEP 1: Loading datasets ═══")
    frames = []

    loaders = [
        ("GoEmotions",        load_go_emotions),
        ("CARER Emotions",    load_carer_emotions),
        ("Dreaddit",          load_dreaddit),
        ("Suicide Watch",     load_suicide_watch),
        ("Depression",        load_depression),
        ("Arabic Sentiment",  load_arabic_sentiment),
        ("Curated Seed",      generate_seed_data),
    ]

    for name, loader in loaders:
        try:
            df = loader()
            if df is not None and len(df) > 0:
                frames.append(df)
                print(f"  ✅ {name}: {len(df)} samples")
        except Exception as e:
            print(f"  ❌ {name} failed: {e}")

    if not frames:
        print("  ⚠️  All loaders failed — using curated seed only")
        return generate_seed_data()

    combined = pd.concat(frames, ignore_index=True)
    print(f"\n  Total raw: {len(combined)} samples")
    return combined


def clean_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Clean text, filter invalid samples."""
    print("\n═══ STEP 2: Cleaning ═══")
    df = df.copy()
    df['text'] = df.apply(
        lambda r: clean_text(str(r['text']), str(r.get('lang', 'auto'))), axis=1
    )
    before = len(df)
    df = df[df['text'].str.len() >= 10].copy()
    df = df[df['label'].isin(list(LABELS.keys()))].copy()
    print(f"  Dropped {before - len(df)} invalid rows → {len(df)} remaining")
    return df


def deduplicate(df: pd.DataFrame) -> pd.DataFrame:
    """Remove exact duplicates (same text + label)."""
    print("\n═══ STEP 3: Deduplication ═══")
    before = len(df)
    df = df.drop_duplicates(subset=['text', 'label']).reset_index(drop=True)
    print(f"  Removed {before - len(df)} duplicates → {len(df)} remaining")
    return df


def balance_classes(df: pd.DataFrame) -> pd.DataFrame:
    """
    Balance classes:
    - Augment minority classes → MIN_SAMPLES_PER_CLASS
    - Cap majority classes   → MAX_SAMPLES_PER_CLASS
    """
    from augmentation import augment_dataframe
    print("\n═══ STEP 4: Class balancing ═══")

    dist = df['label'].value_counts()
    print("  Before balancing:")
    for label, count in dist.items():
        status = "⬆️ augment" if count < MIN_SAMPLES_PER_CLASS else ("⬇️ cap" if count > MAX_SAMPLES_PER_CLASS else "✅ ok")
        print(f"    {label:<12} {count:>5}  {status}")

    # Augment minority
    aug_df = augment_dataframe(df)
    if len(aug_df) > 0:
        df = pd.concat([df, aug_df], ignore_index=True)

    # Cap majority
    frames = []
    for label in df['label'].unique():
        subset = df[df['label'] == label]
        if len(subset) > MAX_SAMPLES_PER_CLASS:
            subset = subset.sample(MAX_SAMPLES_PER_CLASS, random_state=SEED)
        frames.append(subset)

    df = pd.concat(frames, ignore_index=True).sample(frac=1, random_state=SEED).reset_index(drop=True)

    print("\n  After balancing:")
    for label, count in df['label'].value_counts().items():
        print(f"    {label:<12} {count:>5}")

    return df


def split_and_save(df: pd.DataFrame):
    """Split into train/val/test and save to CSV."""
    from sklearn.model_selection import train_test_split
    from config import SPLIT

    print("\n═══ STEP 5: Split & Save ═══")

    # Stratified split
    train_df, temp_df = train_test_split(
        df, test_size=(SPLIT['val'] + SPLIT['test']),
        stratify=df['label'], random_state=SEED
    )
    val_ratio = SPLIT['val'] / (SPLIT['val'] + SPLIT['test'])
    val_df, test_df = train_test_split(
        temp_df, test_size=(1 - val_ratio),
        stratify=temp_df['label'], random_state=SEED
    )

    for split_name, split_df in [('train', train_df), ('val', val_df), ('test', test_df)]:
        path = FINAL_DIR / f"{split_name}.csv"
        split_df.to_csv(path, index=False, encoding='utf-8-sig')
        print(f"  ✅ {split_name}.csv: {len(split_df)} samples → {path}")

    # Label distribution report
    print("\n  Label distribution in train:")
    for label, count in train_df['label'].value_counts().items():
        pct = count / len(train_df) * 100
        bar = '█' * int(pct / 2)
        print(f"    {label:<12} {count:>5} ({pct:4.1f}%) {bar}")

    return train_df, val_df, test_df
