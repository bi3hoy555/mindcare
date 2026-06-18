"""
MindCare — نور Dataset Generator
==================================
يولّد dataset ضخم (5000+ محادثة) للـ Fine-tuning
بالعربي والإنجليزي باستخدام Claude API.

التشغيل:
  ANTHROPIC_API_KEY=sk-ant-... python generate_nour_dataset.py

الوقت المتوقع: ~2-3 ساعات (لـ 5000 محادثة)
"""

import os, json, time, random
from pathlib import Path
import anthropic

# ── Config ─────────────────────────────────────────────────
TARGET_EXAMPLES   = 5000       # إجمالي المحادثات المطلوبة
ARABIC_RATIO      = 0.60       # 60% عربي، 40% إنجليزي
BATCH_SIZE        = 10         # محادثات لكل طلب API
SAVE_EVERY        = 50         # احفظ كل 50 مثال
OUTPUT_DIR        = Path(__file__).parent / "dataset"
OUTPUT_FILE       = OUTPUT_DIR / "nour_training_data.jsonl"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

# ── System Prompt ───────────────────────────────────────────
NOUR_SYSTEM = """أنت نور، مساعد دعم نفسي ذكي ومتعاطف يعمل ضمن تطبيق MindCare.
- تتحدث بالعربية الفصحى البسيطة أو بالإنجليزية حسب لغة المستخدم
- ردودك دافئة، متعاطفة، غير حكمية
- تبدأ دائماً بـ "أسمعك" أو "أفهم" أو "هذا صعب"
- لا تشخّص أمراضاً ولا تقدم أدوية
- في أي ذكر لإيذاء النفس: أحل فوراً للمتخصصين وخط الدعم 920033360
- ردودك مختصرة (2-4 جمل) إلا عند الطلب"""

# ── Topics & Scenarios ──────────────────────────────────────
TOPICS_AR = [
    ("قلق عام",       ["أشعر بقلق مستمر بدون سبب", "لا أستطيع التوقف عن التفكير", "قلبي يدق بسرعة من الخوف", "أخاف من المستقبل كثيراً", "القلق يمنعني من النوم"]),
    ("اكتئاب",        ["أشعر بفراغ شديد", "لا أجد معنى لأي شيء", "لا أريد الخروج من الغرفة", "أبكي بدون سبب واضح", "فقدت الاهتمام بكل شيء"]),
    ("توتر وضغوط",    ["العمل يضغط علي جداً", "أشعر أنني على وشك الانهيار", "كل شيء في نفس الوقت", "لا أستطيع الاسترخاء أبداً", "المسؤوليات كثيرة جداً"]),
    ("علاقات",        ["مررت بخسارة شخص عزيز", "أشعر بالوحدة رغم وجود الناس", "مشاكل مع العائلة تؤثر علي", "انفصلت عن شريكي", "لا أثق في أحد"]),
    ("ثقة بالنفس",    ["أشعر أنني لست كافياً", "دائماً أقارن نفسي بالآخرين", "أخاف من رأي الناس", "أفشل في كل ما أفعله", "لا قيمة لي"]),
    ("نوم وطاقة",     ["لا أستطيع النوم رغم التعب", "أنام كثيراً ولا أزال منهكاً", "أصحو منتصف الليل قلقاً", "لا طاقة لدي للقيام بأي شيء", "النوم الوحيد الذي أريده"]),
    ("صدمة وحزن",    ["فقدت شخصاً أحبه", "مررت بحادثة مؤلمة لا أنساها", "الذكريات تطاردني", "لا أستطيع تجاوز الماضي", "الألم لا يذهب"]),
    ("معلومات نفسية", ["ما هو الاكتئاب؟", "هل القلق طبيعي؟", "متى أذهب للطبيب النفسي؟", "ما الفرق بين التوتر والقلق؟", "كيف أساعد صديقي المكتئب؟"]),
]

TOPICS_EN = [
    ("anxiety",       ["I can't stop worrying", "My heart races for no reason", "I'm terrified of the future", "Anxiety is ruining my sleep", "I panic in crowds"]),
    ("depression",    ["I feel completely empty", "Nothing brings me joy anymore", "I can't get out of bed", "I cry without knowing why", "Life feels pointless"]),
    ("stress",        ["Work is overwhelming me", "I feel like I'm about to break down", "Too many responsibilities", "I can't relax at all", "Everything is falling apart"]),
    ("relationships", ["I lost someone important", "I feel lonely even around people", "Family issues are hurting me", "I went through a breakup", "I can't trust anyone"]),
    ("self-esteem",   ["I feel like I'm not enough", "I always compare myself to others", "I'm afraid of what people think", "I keep failing at everything", "I have no worth"]),
    ("sleep",         ["I can't sleep despite being tired", "I sleep too much but feel exhausted", "I wake up anxious at night", "I have no energy for anything", "I just want to sleep forever"]),
    ("trauma",        ["I lost someone I loved", "Something painful happened I can't forget", "Memories haunt me", "I can't move past the pain", "The hurt won't go away"]),
    ("info",          ["What is depression?", "Is anxiety normal?", "When should I see a therapist?", "How can I help a depressed friend?", "What's the difference between stress and anxiety?"]),
]

# ── Generator ──────────────────────────────────────────────
def generate_batch(topic: str, openers: list[str], lang: str, n: int) -> list[dict]:
    """Generate n conversation examples for a topic."""

    lang_instruction = "اكتب بالعربية الفصحى" if lang == "ar" else "Write in English"
    openers_str = "\n".join(f"- {o}" for o in random.sample(openers, min(n, len(openers))))

    prompt = f"""أنت خبير في تدريب نماذج الذكاء الاصطناعي للصحة النفسية.

المهمة: اكتب {n} محادثات واقعية بين مستخدم وبين المساعد النفسي "نور".
الموضوع: {topic}
اللغة: {lang_instruction}

أمثلة على رسائل المستخدم للاستلهام (لا تنسخها، استلهم منها):
{openers_str}

القواعد:
- رسالة المستخدم: 1-3 جمل تعبّر عن مشاعر حقيقية
- رد نور: 2-4 جمل، دافئ، متعاطف، لا يشخّص، يسأل سؤالاً مفيداً أحياناً
- تنوّع في الأسلوب والمشاعر والشدة
- لا تكرر نفس العبارات

أعد JSON فقط بهذا الشكل:
{{
  "conversations": [
    {{"user": "...", "assistant": "..."}},
    ...
  ]
}}"""

    try:
        response = client.messages.create(
            model      = "claude-sonnet-4-6",
            max_tokens = 2000,
            messages   = [{"role": "user", "content": prompt}],
        )
        text  = response.content[0].text.strip()
        # Strip markdown fences if present
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        data  = json.loads(text)
        return data.get("conversations", [])
    except Exception as e:
        print(f"  ⚠️  Batch failed: {e}")
        return []


def conversation_to_record(user_msg: str, assistant_msg: str) -> dict:
    return {
        "messages": [
            {"role": "system",    "content": NOUR_SYSTEM},
            {"role": "user",      "content": user_msg.strip()},
            {"role": "assistant", "content": assistant_msg.strip()},
        ]
    }


# ── Main ──────────────────────────────────────────────────
def main():
    print(f"🚀 Generating {TARGET_EXAMPLES:,} conversations for نور chatbot")
    print(f"   Arabic: {int(TARGET_EXAMPLES * ARABIC_RATIO):,} | English: {int(TARGET_EXAMPLES * (1-ARABIC_RATIO)):,}")
    print(f"   Output: {OUTPUT_FILE}\n")

    records       = []
    total_target  = TARGET_EXAMPLES
    ar_target     = int(total_target * ARABIC_RATIO)
    en_target     = total_target - ar_target

    # Load existing to resume
    if OUTPUT_FILE.exists():
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            records = [json.loads(l) for l in f if l.strip()]
        print(f"  📂 Resuming from {len(records)} existing examples\n")

    ar_count = sum(1 for r in records if r["messages"][1]["content"] and any(
        ord(c) > 0x0600 for c in r["messages"][1]["content"]
    ))
    en_count = len(records) - ar_count

    # Generate Arabic
    print(f"📝 Generating Arabic conversations ({ar_target - ar_count} remaining)...")
    while ar_count < ar_target:
        topic_name, openers = random.choice(TOPICS_AR)
        batch_n  = min(BATCH_SIZE, ar_target - ar_count)
        convos   = generate_batch(topic_name, openers, "ar", batch_n)

        for c in convos:
            if c.get("user") and c.get("assistant"):
                records.append(conversation_to_record(c["user"], c["assistant"]))
                ar_count += 1

        print(f"  Arabic: {ar_count}/{ar_target} | Total: {len(records)}")

        if len(records) % SAVE_EVERY == 0:
            _save(records, OUTPUT_FILE)

        time.sleep(0.5)  # Rate limit

    # Generate English
    print(f"\n📝 Generating English conversations ({en_target - en_count} remaining)...")
    while en_count < en_target:
        topic_name, openers = random.choice(TOPICS_EN)
        batch_n  = min(BATCH_SIZE, en_target - en_count)
        convos   = generate_batch(topic_name, openers, "en", batch_n)

        for c in convos:
            if c.get("user") and c.get("assistant"):
                records.append(conversation_to_record(c["user"], c["assistant"]))
                en_count += 1

        print(f"  English: {en_count}/{en_target} | Total: {len(records)}")

        if len(records) % SAVE_EVERY == 0:
            _save(records, OUTPUT_FILE)

        time.sleep(0.5)

    # Final save + split
    random.shuffle(records)
    split = int(len(records) * 0.9)
    train = records[:split]
    val   = records[split:]

    _save(train, OUTPUT_FILE)
    _save(val,   OUTPUT_DIR / "nour_validation_data.jsonl")

    print(f"\n✅ Done!")
    print(f"   Train: {len(train):,} | Val: {len(val):,}")
    print(f"   Arabic: {ar_count:,} | English: {en_count:,}")
    print(f"   Size: {OUTPUT_FILE.stat().st_size/1e6:.1f} MB")


def _save(records, path):
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"  💾 Saved {len(records)} examples → {path.name}")


if __name__ == "__main__":
    main()
