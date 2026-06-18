# services/chat_service.py
"""
Chat service — يستخدم الموديل المحلي المدرّب (نور) بدل Claude API.
الموديل يُحمَّل مرة واحدة عند بدء التشغيل ويخدم كل الطلبات.
عند غياب الموديل، يُستخدم نظام تطابق الأنماط المدمج (fallback).
"""
import os
import re
import random
import logging
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

from core.schemas import ChatResponse

logger = logging.getLogger(__name__)

# ── Crisis detection ────────────────────────────────────────────────────
CRISIS_KEYWORDS = [
    "انتحار", "أقتل نفسي", "لا أريد العيش", "إيذاء نفسي",
    "suicide", "kill myself", "end my life", "self harm", "want to die",
]
CRISIS_RESPONSE = (
    "أسمعك، وأنا هنا معك الآن. 💜\n"
    "ما تشعر به مؤلم جداً، وأنت لست وحدك.\n"
    "👉 تحدث مع متخصص: خط الدعم النفسي: 920033360 | الطوارئ: 911"
)

SYSTEM_PROMPT = (
    "أنت نور، مساعد دعم نفسي ذكي ومتعاطف يعمل ضمن تطبيق MindCare.\n"
    "- تتحدث بالعربية أو الإنجليزية حسب لغة المستخدم\n"
    "- ردودك دافئة ومتعاطفة وغير حكمية\n"
    "- تبدأ دائماً بـ \"أسمعك\" أو \"أفهم\" أو \"هذا صعب\"\n"
    "- لا تشخّص أمراضاً ولا تقدم أدوية\n"
    "- في أي ذكر لإيذاء النفس: أحل فوراً للمتخصصين"
)

# ══════════════════════════════════════════════════════════════════════
#  PATTERN-BASED FALLBACK CHATBOT (from chatbot.ipynb — Task 3)
#  Activates automatically when the local Nour model is not found.
# ══════════════════════════════════════════════════════════════════════

_PATTERNS = [
    {
        "patterns": ["حزين","زهقت","مش قادر","تعبان","sad","depressed","hopeless",
                     "عايز ابكي","نفسي اعيط","مش عارف اكمل","exhausted emotionally"],
        "responses": [
            "أنا سامعك وحاسس بيك. الحزن جزء من الحياة، بس مش لازم تعيشه لوحدك.",
            "من الطبيعي إنك تحس بالحزن أحياناً. خبرني أكتر — إيه اللي بيضايقك؟",
            "أنا هنا معاك. الألم ده حقيقي وأنا مش هاخده بخفة.",
        ],
    },
    {
        "patterns": ["قلقان","خايف","مش قادر أنام","قلق","anxious","anxiety",
                     "panic","worried","scared","متوتر","قلب بيدق"],
        "responses": [
            "القلق صعب جداً. جرب تاخد نفس عميق ببطء وتركز على اللحظة دي.",
            "خوفك واضح. إيه اللي بيقلقك تحديداً؟",
            "القلق بيكدب علينا كتير. أنت أقوى مما بيقولك.",
        ],
    },
    {
        "patterns": ["وحيد","محدش بيفهمني","lonely","alone","isolated","مفيش حد جنبي"],
        "responses": [
            "الشعور بالوحدة من أصعب الأحاسيس. أنا هنا وبسمعك.",
            "محدش لازم يعيش الوحدة دي. خبرني أكتر عن اللي بتحس بيه.",
            "بتحس إنك وحيد حتى وسط ناس؟ ده موجع جداً.",
        ],
    },
    {
        "patterns": ["زعلان","angry","frustrated","upset","متضايق","everything is wrong"],
        "responses": [
            "الزعل ده مفهوم. إيه اللي حصل؟",
            "الإحساس بالإحباط طبيعي. خبرني أكتر.",
            "أنا سامعك وحاسس بالضغط اللي عليك.",
        ],
    },
    {
        "patterns": ["مش لاقي هدف","ما فيش فايدة","no purpose","meaningless","what's the point"],
        "responses": [
            "الإحساس ده بيجي أوقات كتير. الهدف مش لازم يبان دايماً واضح.",
            "حياتك ليها قيمة حتى لو مش حاسس بيها دلوقتي.",
            "إيه آخر حاجة حسيت إنها استاهلت؟",
        ],
    },
    {
        "patterns": ["مرهق","مجهد","burnout","exhausted","overwhelmed","مش قادر أكمل"],
        "responses": [
            "الإرهاق ده حقيقي. جسمك وعقلك محتاجين راحة.",
            "لما بنحمل أكتر مما نتحمل، الجسم بيتكلم. سمعه.",
            "إيه أكتر حاجة بتثقل عليك دلوقتي؟",
        ],
    },
    {
        "patterns": ["مضغوط","stress","stressed","pressure","ضغط نفسي"],
        "responses": [
            "الضغط النفسي بيأثر على كل حاجة. خد لحظة لنفسك دلوقتي.",
            "إيه اللي بيضغط عليك أكتر حالياً؟",
            "حاول تاخد بريك صغير، جسمك محتاج كده.",
        ],
    },
    {
        "patterns": ["مش بنام","insomnia","trouble sleeping","نوم متقطع"],
        "responses": [
            "النوم بيتأثر بسرعة بالحالة النفسية. حاول تقلل الشاشات قبل النوم.",
            "بتنام كام ساعة تقريباً في اليوم؟",
            "قلة النوم بتأثر على كل حاجة، خد بالك من نفسك.",
        ],
    },
    {
        "patterns": ["شكراً","thank you","thanks","ممنون","شكرا"],
        "responses": [
            "أنا سعيد إني قدرت أساعدك. أنا هنا دايماً.",
            "العفو. مهم إنك تتكلم عن اللي بتحس بيه.",
        ],
    },
    {
        "patterns": ["كويس","بخير","تمام","fine","good","okay","alright","better"],
        "responses": [
            "كويس إنك بخير! إيه اللي بيخليك تحس بكده النهاردة؟",
            "الحمد لله. إيه الجميل اللي في يومك؟",
        ],
    },
    {
        "patterns": ["hello","hi","hey","مرحبا","أهلا","السلام عليكم","ازيك","عامل ايه"],
        "responses": [
            "أهلاً! أنا هنا أسمعك. إزيك؟",
            "مرحبا! كيف حالك النهارده؟",
            "Hello! I'm here for you. How are you feeling today?",
        ],
    },
    {
        "patterns": ["وداع","bye","goodbye","مع السلامة","تصبح على خير"],
        "responses": [
            "مع السلامة، خد بالك من نفسك.",
            "إلى اللقاء، أنا هنا لو احتجت أي وقت.",
        ],
    },
]

_CRISIS_WORDS = [
    "انتحار","أموت","suicide","kill myself","end it","self harm",
    "أختفي","تعبت من الحياة","want to die","هموت نفسي",
]
_SAD_WORDS = ["sad","حزين","قلقان","anxious","depressed","زهقان"]

_CRISIS_RESP = (
    "أنا قلقان عليك جداً دلوقتي. الأفكار دي خطيرة وأنت تستحق مساعدة متخصصة. 💜\n"
    "من فضلك كلم خط نجدة الصحة النفسية فوراً أو اروح أقرب مستشفى.\n"
    "📞 خط الدعم النفسي: 920033360 | 🚨 الطوارئ: 911"
)
_DEFAULT_RESP = "أنا هنا أسمعك. خبرني أكتر عن اللي بتحس بيه."


def _pattern_response(message: str) -> str:
    """Rule-based response used as fallback when the Nour model is absent."""
    txt = message.lower()

    if any(w in txt for w in _CRISIS_WORDS):
        return _CRISIS_RESP

    for entry in _PATTERNS:
        if any(p.lower() in txt for p in entry["patterns"]):
            return random.choice(entry["responses"])

    if any(w in txt for w in _SAD_WORDS):
        return "أنا سامعك. الإحساس ده صعب. خبرني أكتر عن اللي بتمر بيه."

    return _DEFAULT_RESP

# ── Model singleton ─────────────────────────────────────────────────────
_tokenizer: Optional[AutoTokenizer]          = None
_model:     Optional[AutoModelForCausalLM]   = None
_device:    str                              = "cpu"

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = Path(os.getenv("NOUR_MODEL_PATH", BASE_DIR / "nour_model"))
if not MODEL_DIR.is_absolute():
    MODEL_DIR = (BASE_DIR / MODEL_DIR).resolve()


def _load_model():
    """يحمّل الموديل مرة واحدة فقط عند أول طلب."""
    global _tokenizer, _model, _device

    if _model is not None:
        return                          # مُحمَّل مسبقاً

    if not MODEL_DIR.exists():
        raise FileNotFoundError(
            f"نور model not found at {MODEL_DIR}\n"
            "Run: python finetune_nour.py"
        )

    _device    = "cuda" if torch.cuda.is_available() else "cpu"
    dtype      = torch.float16 if _device == "cuda" else torch.float32

    logger.info(f"Loading Nour model from {MODEL_DIR} on {_device.upper()}...")

    _tokenizer = AutoTokenizer.from_pretrained(str(MODEL_DIR))
    _model     = AutoModelForCausalLM.from_pretrained(
        str(MODEL_DIR),
        torch_dtype=dtype,
    ).to(_device)
    _model.eval()

    logger.info("✅ Nour model loaded and ready.")


def _is_crisis(text: str) -> bool:
    t = text.lower()
    return any(kw.lower() in t for kw in CRISIS_KEYWORDS)


def _build_prompt(message: str, history: list[dict]) -> str:
    """
    يبني prompt بصيغة ChatML:
        <|im_start|>system\\n...<|im_end|>
        <|im_start|>user\\n...<|im_end|>
        <|im_start|>assistant\\n...<|im_end|>
        ...
        <|im_start|>user\\n{message}<|im_end|>
        <|im_start|>assistant\\n          ← يبدأ الموديل من هنا
    """
    parts = [f"<|im_start|>system\n{SYSTEM_PROMPT}<|im_end|>"]

    # آخر 6 رسائل من التاريخ (3 أدوار)
    for turn in history[-6:]:
        role    = turn.get("role", "user")
        content = turn.get("content", "").strip()
        parts.append(f"<|im_start|>{role}\n{content}<|im_end|>")

    # رسالة المستخدم الحالية
    parts.append(f"<|im_start|>user\n{message.strip()}<|im_end|>")
    parts.append("<|im_start|>assistant\n")

    return "\n".join(parts)


async def chat_with_ai(message: str, history: list[dict]) -> ChatResponse:
    ts = datetime.now(timezone.utc).isoformat()

    # ── Crisis check ────────────────────────────────────────────────
    if _is_crisis(message):
        return ChatResponse(reply=CRISIS_RESPONSE, is_crisis=True, timestamp=ts)

    # ── Load model if needed ────────────────────────────────────────
    try:
        _load_model()
    except FileNotFoundError:
        # ── Fallback: pattern-based chatbot (chatbot.ipynb) ─────────
        logger.info("Nour model not found — using pattern-based fallback")
        return ChatResponse(
            reply=_pattern_response(message),
            is_crisis=False,
            timestamp=ts,
        )

    # ── Generate response ───────────────────────────────────────────
    try:
        prompt  = _build_prompt(message, history)
        inputs  = _tokenizer(
            prompt,
            return_tensors="pt",
            truncation=True,
            max_length=512,
        ).to(_device)

        eos_id = _tokenizer.convert_tokens_to_ids("<|im_end|>")

        with torch.no_grad():
            output_ids = _model.generate(
                **inputs,
                max_new_tokens   = 120,
                do_sample        = True,
                temperature      = 0.75,
                top_p            = 0.90,
                repetition_penalty = 1.2,
                pad_token_id     = _tokenizer.pad_token_id,
                eos_token_id     = eos_id,
            )

        # استخراج الرد الجديد فقط
        new_ids = output_ids[0][inputs["input_ids"].shape[-1]:]
        reply   = _tokenizer.decode(new_ids, skip_special_tokens=True).strip()

        if not reply:
            reply = "أسمعك. هل تريد أن تخبرني أكثر؟"

        return ChatResponse(reply=reply, is_crisis=False, timestamp=ts)

    except Exception as e:
        logger.error(f"Generation error: {e}")
        return ChatResponse(
            reply="عذراً، حدث خطأ. حاول مرة أخرى.",
            is_crisis=False,
            timestamp=ts,
        )
