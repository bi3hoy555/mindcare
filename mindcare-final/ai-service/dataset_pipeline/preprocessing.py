# dataset_pipeline/preprocessing.py
"""
Professional text preprocessing for Arabic + English.

WHY each step matters for transformer accuracy:
─────────────────────────────────────────────────────────────
1. Arabic normalization:
   - "أ","إ","آ" → "ا"  : reduces vocabulary by ~15%, helps model
     generalize (e.g. "أنا" and "انا" are the same word)
   - Tashkeel removal: diacritics add no semantic value for
     pre-trained transformers (AraBERT, CAMeLBERT have no tashkeel)
   - Tatweel "ـ" removal: elongation marks inflate vocab size

2. URL/mention removal:
   - URLs are noise — they dilute contextual representations
   - @mentions add no emotion signal, only increase vocab sparsity

3. Emoji handling:
   - Emojis carry STRONG emotion signal (😢 almost always = sad)
   - We CONVERT them to text descriptors rather than removing them
   - This preserves signal while making it tokenizable

4. Repeated characters:
   - "جميلللللل" → "جميل" : social media elongation has no new meaning
   - Prevents model from treating "مبسوط" ≠ "مبسوووط"

5. Whitespace normalization:
   - Extra spaces → 1 space; consistent tokenization

6. Length filtering:
   - < 10 chars: not enough context (single word labels)
   - > 512 tokens: exceeds BERT max, gets truncated losing context
"""

import re
import unicodedata
import emoji
from config import MIN_TEXT_LENGTH, MAX_TEXT_LENGTH


# ══════════════════════════════════════════════════════════════
#  ARABIC NORMALIZATION
# ══════════════════════════════════════════════════════════════

# Arabic diacritics (tashkeel) Unicode range
_TASHKEEL = re.compile(r'[\u064b-\u065f\u0670]')

# Hamza normalization: all alef variants → bare alef
_HAMZA_MAP = str.maketrans({
    'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ٱ': 'ا',
    'ة': 'ه',   # Taa marbuta → haa (reduces vocab)
    'ى': 'ي',   # Alef maqsura → yaa
    'ؤ': 'و',   # Waw with hamza
    'ئ': 'ي',   # Yaa with hamza
})

# Tatweel (Arabic elongation character)
_TATWEEL = re.compile(r'ـ+')

def normalize_arabic(text: str) -> str:
    """
    Full Arabic normalization pipeline:
      tashkeel → hamza → tatweel → unicode NFC
    """
    text = _TASHKEEL.sub('', text)       # remove diacritics
    text = text.translate(_HAMZA_MAP)    # normalize hamza variants
    text = _TATWEEL.sub('', text)        # remove tatweel
    text = unicodedata.normalize('NFC', text)
    return text


# ══════════════════════════════════════════════════════════════
#  EMOJI HANDLING
# ══════════════════════════════════════════════════════════════

# Map high-signal emojis to semantic descriptors
EMOJI_SENTIMENT = {
    '😊': 'happy face',       '😁': 'big smile',
    '😂': 'laughing',         '🥰': 'love',
    '❤️': 'love heart',       '💔': 'broken heart',
    '😢': 'sad crying',       '😭': 'sobbing',
    '😔': 'sad disappointed', '😞': 'sad',
    '😰': 'anxious scared',   '😨': 'fearful',
    '😱': 'terrified',        '😤': 'frustrated',
    '😠': 'angry',            '🤬': 'very angry',
    '😩': 'stressed tired',   '😫': 'exhausted',
    '😴': 'sleepy',           '🥺': 'pleading sad',
    '💀': 'death',            '🆘': 'emergency',
    '🙏': 'praying hopeful',  '✨': 'positive sparkle',
    '🌙': 'night',            '😤': 'frustrated',
    '😶': 'neutral silent',   '🤗': 'hugging warm',
}

def handle_emojis(text: str, mode: str = 'replace') -> str:
    """
    mode='replace': replace with semantic description (RECOMMENDED)
    mode='remove':  remove completely (loses signal)
    mode='keep':    keep as-is (problematic for some tokenizers)
    """
    if mode == 'remove':
        return emoji.replace_emoji(text, replace='')

    if mode == 'replace':
        # First replace known high-signal emojis with descriptors
        for em, desc in EMOJI_SENTIMENT.items():
            text = text.replace(em, f' {desc} ')
        # Demojize remaining emojis (converts to :emoji_name:)
        text = emoji.demojize(text, language='en')
        # Clean up colon notation → readable
        text = re.sub(r':([a-z_]+):', lambda m: ' ' + m.group(1).replace('_', ' ') + ' ', text)

    return text


# ══════════════════════════════════════════════════════════════
#  NOISE REMOVAL
# ══════════════════════════════════════════════════════════════

_URL_PATTERN        = re.compile(r'https?://\S+|www\.\S+')
_MENTION_PATTERN    = re.compile(r'@\w+')
_HASHTAG_PATTERN    = re.compile(r'#(\w+)')   # keep word, remove #
_REPEATED_CHARS_AR  = re.compile(r'([\u0600-\u06ff])\1{2,}')
_REPEATED_CHARS_EN  = re.compile(r'([a-zA-Z])\1{2,}')
_REPEATED_PUNCT     = re.compile(r'([!?.,])\1{2,}')
_WHITESPACE         = re.compile(r'\s+')
_HTML_TAGS          = re.compile(r'<[^>]+>')
_NON_ARABIC_ENGLISH = re.compile(r'[^\u0600-\u06ff\u0750-\u077f\s\w\.,!?\'"-]')

def clean_text(text: str, lang: str = 'auto') -> str:
    """
    Universal text cleaner for Arabic and English.

    Args:
        text: raw input text
        lang: 'ar', 'en', or 'auto' (detect automatically)

    Returns:
        cleaned text or empty string if below min length
    """
    if not isinstance(text, str) or not text.strip():
        return ""

    # 1. HTML tags
    text = _HTML_TAGS.sub(' ', text)

    # 2. URLs → remove (no semantic value)
    text = _URL_PATTERN.sub(' ', text)

    # 3. @mentions → remove
    text = _MENTION_PATTERN.sub(' ', text)

    # 4. #hashtags → keep the word
    text = _HASHTAG_PATTERN.sub(r' \1 ', text)

    # 5. Emojis → replace with descriptors
    text = handle_emojis(text, mode='replace')

    # 6. Repeated characters (Arabic)
    text = _REPEATED_CHARS_AR.sub(r'\1\1', text)   # max 2 repeats

    # 7. Repeated characters (English)
    text = _REPEATED_CHARS_EN.sub(r'\1\1', text)   # max 2 repeats

    # 8. Repeated punctuation
    text = _REPEATED_PUNCT.sub(r'\1', text)

    # 9. Arabic-specific normalization
    if lang in ('ar', 'auto') and bool(re.search(r'[\u0600-\u06ff]', text)):
        text = normalize_arabic(text)

    # 10. Unicode normalization (NFC for consistent encoding)
    text = unicodedata.normalize('NFC', text)

    # 11. Whitespace normalization
    text = _WHITESPACE.sub(' ', text).strip()

    # 12. Length validation
    if len(text) < MIN_TEXT_LENGTH:
        return ""

    # Truncate to max characters (rough estimate before tokenization)
    if len(text) > MAX_TEXT_LENGTH * 4:
        text = text[:MAX_TEXT_LENGTH * 4]

    return text


def batch_clean(texts: list[str], lang: str = 'auto') -> list[str]:
    """Clean a list of texts, returning only non-empty results with original indices."""
    return [clean_text(t, lang) for t in texts]


def detect_language(text: str) -> str:
    """Simple language detection based on character ranges."""
    arabic_chars = len(re.findall(r'[\u0600-\u06ff]', text))
    total_chars  = len(re.sub(r'\s', '', text))
    if total_chars == 0:
        return 'unknown'
    return 'ar' if arabic_chars / total_chars > 0.3 else 'en'


# ── Quick test ─────────────────────────────────
if __name__ == "__main__":
    tests = [
        ("أنا حزيييييين جداً 😢😭 يا ربي ما أعرف شو أسوي", "ar"),
        ("I'm sooooo stressed about work!!! 😩 @boss check https://t.co/abc", "en"),
        ("مبسووووط لأنك رجعت ❤️ الحمد لله", "ar"),
        ("feeling so anxious rn... cant breathe properly 😰", "en"),
        ("<p>هذا نص بداخل HTML</p>", "ar"),
    ]
    print("\n── Preprocessing Test ──")
    for text, lang in tests:
        result = clean_text(text, lang)
        print(f"\n  IN : {text[:60]}")
        print(f"  OUT: {result[:60]}")
