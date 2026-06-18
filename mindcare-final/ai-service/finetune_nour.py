#!/usr/bin/env python3
"""
finetune_nour.py — Fine-tune AraGPT2 على داتا نور
=====================================================
يحوّل nour_training_data.jsonl إلى نموذج محلي يعمل بدون أي API

الاستخدام:
    pip install trl accelerate datasets
    python finetune_nour.py

النتيجة:
    ai-service/nour_model/   ← الموديل المدرّب جاهز للاستخدام
"""

import json
import logging
from pathlib import Path
from typing import Optional

import torch
from datasets import Dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TrainingArguments,
    DataCollatorForLanguageModeling,
    Trainer,
    EarlyStoppingCallback,
)

# ── Paths ──────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).parent
DATA_PATH   = BASE_DIR / "dataset" / "nour_training_data.jsonl"
VAL_PATH    = BASE_DIR / "dataset" / "nour_validation_data.jsonl"
OUTPUT_DIR  = BASE_DIR / "nour_model"

# ── Config ─────────────────────────────────────────────────────────────
BASE_MODEL  = "aubmindlab/aragpt2-base"   # Arabic GPT-2 ~124M params
MAX_LENGTH  = 256                          # أقصى طول للنص
EPOCHS      = 3                            # 3 كافية مع 40k مثال
BATCH_SIZE  = 4
LR          = 3e-5

# ── Logging ────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ══════════════════════════════════════════════════════════════════════
#  1. تحويل الداتا إلى نص قابل للتدريب
# ══════════════════════════════════════════════════════════════════════
def build_text(messages: list[dict]) -> str:
    """
    يحوّل محادثة JSON إلى نص بصيغة ChatML:
        <|im_start|>system\\n...<|im_end|>
        <|im_start|>user\\n...<|im_end|>
        <|im_start|>assistant\\n...<|im_end|>
    """
    parts = []
    for msg in messages:
        role    = msg["role"]
        content = msg["content"].strip()
        parts.append(f"<|im_start|>{role}\n{content}<|im_end|>")
    return "\n".join(parts) + "\n"


def load_jsonl(path: Path) -> list[str]:
    texts = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            texts.append(build_text(record["messages"]))
    log.info(f"Loaded {len(texts)} examples from {path.name}")
    return texts


# ══════════════════════════════════════════════════════════════════════
#  2. Tokenize
# ══════════════════════════════════════════════════════════════════════
def tokenize(texts: list[str], tokenizer) -> Dataset:
    def _tok(batch):
        return tokenizer(
            batch["text"],
            truncation=True,
            max_length=MAX_LENGTH,
            padding=False,
        )

    ds = Dataset.from_dict({"text": texts})
    ds = ds.map(_tok, batched=True, remove_columns=["text"])
    ds = ds.map(lambda x: {"labels": x["input_ids"].copy()})
    return ds


# ══════════════════════════════════════════════════════════════════════
#  3. Training
# ══════════════════════════════════════════════════════════════════════
def train():
    device = "cuda" if torch.cuda.is_available() else "cpu"
    fp16   = device == "cuda"
    log.info(f"Device: {device.upper()} | fp16: {fp16}")

    # ── Load tokenizer ──────────────────────────────────────────────
    log.info(f"Loading tokenizer: {BASE_MODEL}")
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)

    # إضافة special tokens للـ ChatML
    special_tokens = {
        "pad_token":        "<|pad|>",
        "additional_special_tokens": [
            "<|im_start|>", "<|im_end|>",
        ],
    }
    tokenizer.add_special_tokens(special_tokens)

    # ── Load model ──────────────────────────────────────────────────
    log.info(f"Loading model: {BASE_MODEL}")
    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL,
        torch_dtype=torch.float16 if fp16 else torch.float32,
    )
    model.resize_token_embeddings(len(tokenizer))
    model.to(device)
    log.info(f"Parameters: {sum(p.numel() for p in model.parameters()):,}")

    # ── Load & tokenize data ────────────────────────────────────────
    train_texts = load_jsonl(DATA_PATH)
    val_texts   = load_jsonl(VAL_PATH)

    train_ds = tokenize(train_texts, tokenizer)
    val_ds   = tokenize(val_texts,   tokenizer)
    log.info(f"Train: {len(train_ds)} | Val: {len(val_ds)}")

    # ── Training args ───────────────────────────────────────────────
    args = TrainingArguments(
        output_dir            = str(OUTPUT_DIR / "checkpoints"),
        num_train_epochs      = EPOCHS,
        per_device_train_batch_size = BATCH_SIZE,
        per_device_eval_batch_size  = BATCH_SIZE,
        gradient_accumulation_steps = 4,        # effective batch = 16
        learning_rate         = LR,
        warmup_ratio          = 0.1,
        lr_scheduler_type     = "cosine",
        weight_decay          = 0.01,
        fp16                  = fp16,
        logging_steps         = 200,       # كل 200 step — مناسب لـ 40k
        eval_strategy         = "steps",
        eval_steps            = 1000,      # تقييم كل 1000 step
        save_strategy         = "steps",
        save_steps            = 1000,
        load_best_model_at_end= True,
        metric_for_best_model = "eval_loss",
        greater_is_better     = False,
        report_to             = "none",         # بدون wandb/tensorboard
        save_total_limit      = 2,
        dataloader_num_workers= 0,
    )

    collator = DataCollatorForLanguageModeling(
        tokenizer=tokenizer,
        mlm=False,          # Causal LM مش Masked LM
    )

    trainer = Trainer(
        model           = model,
        args            = args,
        train_dataset   = train_ds,
        eval_dataset    = val_ds,
        data_collator   = collator,
        callbacks       = [EarlyStoppingCallback(early_stopping_patience=2)],
    )

    # ── Train ───────────────────────────────────────────────────────
    log.info("🚀 Starting fine-tuning...")
    trainer.train()

    # ── Save final model ────────────────────────────────────────────
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    trainer.save_model(str(OUTPUT_DIR))
    tokenizer.save_pretrained(str(OUTPUT_DIR))
    log.info(f"✅ Model saved → {OUTPUT_DIR}")

    # ── Quick test ──────────────────────────────────────────────────
    log.info("Testing the saved model...")
    _quick_test(str(OUTPUT_DIR), device)


def _quick_test(model_path: str, device: str):
    tok = AutoTokenizer.from_pretrained(model_path)
    mdl = AutoModelForCausalLM.from_pretrained(model_path).to(device)
    mdl.eval()

    prompt = "<|im_start|>system\nأنت نور<|im_end|>\n<|im_start|>user\nأشعر بالحزن<|im_end|>\n<|im_start|>assistant\n"
    ids    = tok(prompt, return_tensors="pt").input_ids.to(device)

    with torch.no_grad():
        out = mdl.generate(
            ids,
            max_new_tokens=80,
            do_sample=True,
            temperature=0.7,
            top_p=0.9,
            pad_token_id=tok.pad_token_id,
            eos_token_id=tok.convert_tokens_to_ids("<|im_end|>"),
        )

    reply = tok.decode(out[0][ids.shape[-1]:], skip_special_tokens=True).strip()
    log.info(f"Test reply: {reply}")


if __name__ == "__main__":
    train()
