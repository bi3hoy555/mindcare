"""
MindCare — Dataset Downloader & Combiner
=========================================
شغّل على جهازك:
  pip install datasets pandas requests
  python download_datasets.py

المصادر:
  1. Counsel Chat           — GitHub (2,129 therapy Q&A)
  2. Amod mental health     — HuggingFace (3,512 counseling)
  3. vibhorag101 PHR        — HuggingFace (9,278 counseling)
  4. EmpatheticDialogues    — HuggingFace (25,000 empathetic)

النتيجة: nour_training_data.jsonl  (~35k-40k محادثة)
"""

import io, json, random, requests
import pandas as pd
from pathlib import Path

OUT_DIR = Path(__file__).parent
SYSTEM  = """أنت نور، مساعد دعم نفسي ذكي ومتعاطف يعمل ضمن تطبيق MindCare.
- تتحدث بالعربية أو الإنجليزية حسب لغة المستخدم
- ردودك دافئة ومتعاطفة وغير حكمية
- لا تشخّص أمراضاً ولا تقدم أدوية
- في أي ذكر لإيذاء النفس: أحل فوراً للمتخصصين"""

def make_record(user, assistant):
    return {"messages": [
        {"role": "system",    "content": SYSTEM},
        {"role": "user",      "content": str(user).strip()[:600]},
        {"role": "assistant", "content": str(assistant).strip()[:800]},
    ]}

records = []

# ── 1. Counsel Chat (GitHub) ──────────────────────────────
print("📥 1/4 Counsel Chat...")
try:
    url = "https://raw.githubusercontent.com/nbertagnolli/counsel-chat/master/data/20200325_counsel_chat.csv"
    df  = pd.read_csv(io.StringIO(requests.get(url).text))
    df  = df.dropna(subset=["questionText","answerText"])
    df  = df[df["upvotes"] >= 1]
    for _, row in df.iterrows():
        records.append(make_record(row["questionText"], row["answerText"]))
    print(f"  ✅ {len(df)} rows added")
except Exception as e:
    print(f"  ❌ Failed: {e}")

# ── 2. Amod mental health counseling ─────────────────────
print("📥 2/4 Amod/mental_health_counseling_conversations...")
try:
    from datasets import load_dataset
    ds = load_dataset("Amod/mental_health_counseling_conversations", split="train")
    for row in ds:
        records.append(make_record(row["Context"], row["Response"]))
    print(f"  ✅ {len(ds)} rows added")
except Exception as e:
    print(f"  ❌ Failed: {e}")
    print("     Try: pip install datasets")

# ── 3. vibhorag101 PHR counseling ────────────────────────
print("📥 3/4 vibhorag101/phr_mental_health_counseling_conversations...")
try:
    from datasets import load_dataset
    ds = load_dataset("vibhorag101/phr_mental_health_counseling_conversations", split="train")
    for row in ds:
        records.append(make_record(row["Context"], row["Response"]))
    print(f"  ✅ {len(ds)} rows added")
except Exception as e:
    print(f"  ❌ Failed: {e}")

# ── 4. EmpatheticDialogues ────────────────────────────────
print("📥 4/4 facebook/empathetic_dialogues...")
try:
    from datasets import load_dataset
    ds = load_dataset("facebook/empathetic_dialogues", split="train")
    # Convert multi-turn to single Q&A pairs
    count = 0
    for row in ds:
        utterances = row.get("utterances", "").split("_conv_")
        if len(utterances) >= 2:
            records.append(make_record(utterances[-2], utterances[-1]))
            count += 1
    print(f"  ✅ {count} pairs added")
except Exception as e:
    print(f"  ❌ Failed: {e}")

# ── 5. Save ───────────────────────────────────────────────
random.shuffle(records)
split = int(len(records) * 0.9)
train = records[:split]
val   = records[split:]

with open(OUT_DIR / "nour_training_data.jsonl", "w", encoding="utf-8") as f:
    for r in train:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

with open(OUT_DIR / "nour_validation_data.jsonl", "w", encoding="utf-8") as f:
    for r in val:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

print(f"\n✅ Done!")
print(f"  Train: {len(train):,} | Val: {len(val):,} | Total: {len(records):,}")
print(f"  Train size: {(OUT_DIR/'nour_training_data.jsonl').stat().st_size/1e6:.1f} MB")
print(f"\nالمصادر:")
print(f"  1. Counsel Chat — github.com/nbertagnolli/counsel-chat (CC BY-SA 4.0)")
print(f"  2. Amod dataset — huggingface.co/datasets/Amod/mental_health_counseling_conversations (Apache 2.0)")
print(f"  3. vibhorag101  — huggingface.co/datasets/vibhorag101/phr_mental_health_counseling_conversations (MIT)")
print(f"  4. EmpatheticDialogues — huggingface.co/datasets/facebook/empathetic_dialogues (Apache 2.0)")
