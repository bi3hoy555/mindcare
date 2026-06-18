"""
MindCare — نور Chatbot Fine-tuning Script
==========================================
Model  : Qwen/Qwen2.5-7B-Instruct  (Arabic + English, Apache 2.0)
Method : QLoRA 4-bit  (يشتغل على 6-8 GB VRAM)
Hardware: Legion 5 Pro (RTX 3060/3070/4060/4070)
Time   : ~2-3 ساعات على RTX 3060
"""

import os, json, torch
from pathlib import Path
from datasets import Dataset
from transformers import (
    AutoTokenizer,
    AutoModelForCausalLM,
    BitsAndBytesConfig,
    TrainingArguments,
)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from trl import SFTTrainer

# ── Config ────────────────────────────────────────────────
BASE_DIR    = Path(__file__).parent.parent
DATASET_DIR = BASE_DIR / "dataset"
OUTPUT_DIR  = Path(__file__).parent / "checkpoints" / "nour_model"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# اختار الموديل حسب الـ VRAM:
#   6 GB → Phi-3.5-mini-instruct  (أصغر، أسرع)
#   8 GB → Qwen2.5-7B-Instruct    (أفضل عربي)
VRAM_GB = torch.cuda.get_device_properties(0).total_memory / 1e9 if torch.cuda.is_available() else 0
if VRAM_GB >= 7.5:
    MODEL_ID = "Qwen/Qwen2.5-7B-Instruct"
    MAX_SEQ  = 512
    BATCH    = 1
    GRAD_ACC = 8
    LORA_R   = 16
else:
    MODEL_ID = "microsoft/Phi-3.5-mini-instruct"
    MAX_SEQ  = 512
    BATCH    = 1
    GRAD_ACC = 4
    LORA_R   = 8

print(f"🖥️  VRAM: {VRAM_GB:.1f} GB")
print(f"🤖  Model: {MODEL_ID}")
print(f"📁  Output: {OUTPUT_DIR}")

# ── 1. Load Dataset ───────────────────────────────────────
def load_jsonl(path):
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records

print("\n📂 Loading dataset...")
train_data = load_jsonl(DATASET_DIR / "nour_training_data.jsonl")
val_data   = load_jsonl(DATASET_DIR / "nour_validation_data.jsonl")
print(f"  Train: {len(train_data)} | Val: {len(val_data)}")

# ── 2. Load Tokenizer ─────────────────────────────────────
print(f"\n🔤 Loading tokenizer: {MODEL_ID}")
tokenizer = AutoTokenizer.from_pretrained(
    MODEL_ID,
    trust_remote_code=True,
    padding_side="right",
)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token

# ── 3. Format conversations ───────────────────────────────
def format_conversation(sample):
    """Convert messages list to model's chat template"""
    messages = sample["messages"]
    text     = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=False,
    )
    return {"text": text}

print("⚙️  Formatting conversations...")
train_dataset = Dataset.from_list(train_data).map(format_conversation)
val_dataset   = Dataset.from_list(val_data).map(format_conversation)
print(f"  Sample:\n{train_dataset[0]['text'][:300]}\n...")

# ── 4. Load Model (4-bit QLoRA) ───────────────────────────
print(f"\n🔧 Loading model with 4-bit quantization...")
bnb_config = BitsAndBytesConfig(
    load_in_4bit               = True,
    bnb_4bit_quant_type        = "nf4",
    bnb_4bit_compute_dtype     = torch.float16,
    bnb_4bit_use_double_quant  = True,
)

model = AutoModelForCausalLM.from_pretrained(
    MODEL_ID,
    quantization_config = bnb_config,
    device_map          = "auto",
    trust_remote_code   = True,
    torch_dtype         = torch.float16,
)
model = prepare_model_for_kbit_training(model)
print(f"  ✅ Model loaded | Params: {sum(p.numel() for p in model.parameters())/1e9:.1f}B")

# ── 5. LoRA Config ────────────────────────────────────────
# Target modules differ per model
if "Qwen" in MODEL_ID:
    target_modules = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
else:
    target_modules = ["qkv_proj", "o_proj", "gate_up_proj", "down_proj"]

lora_config = LoraConfig(
    r              = LORA_R,
    lora_alpha     = LORA_R * 2,
    target_modules = target_modules,
    lora_dropout   = 0.05,
    bias           = "none",
    task_type      = "CAUSAL_LM",
)

model = get_peft_model(model, lora_config)
model.print_trainable_parameters()

# ── 6. Training Args ──────────────────────────────────────
training_args = TrainingArguments(
    output_dir                  = str(OUTPUT_DIR),
    num_train_epochs            = 3,
    per_device_train_batch_size = BATCH,
    per_device_eval_batch_size  = BATCH,
    gradient_accumulation_steps = GRAD_ACC,
    gradient_checkpointing      = True,
    optim                       = "paged_adamw_8bit",
    learning_rate               = 2e-4,
    lr_scheduler_type           = "cosine",
    warmup_ratio                = 0.05,
    logging_steps               = 20,
    eval_strategy               = "steps",
    eval_steps                  = 100,
    save_strategy               = "steps",
    save_steps                  = 100,
    save_total_limit            = 2,
    load_best_model_at_end      = True,
    metric_for_best_model       = "eval_loss",
    fp16                        = True,
    report_to                   = "none",
    dataloader_num_workers      = 0,
)

# ── 7. Trainer ────────────────────────────────────────────
trainer = SFTTrainer(
    model           = model,
    tokenizer       = tokenizer,
    args            = training_args,
    train_dataset   = train_dataset,
    eval_dataset    = val_dataset,
    dataset_text_field = "text",
    max_seq_length  = MAX_SEQ,
    packing         = False,
)

# ── 8. Train ──────────────────────────────────────────────
print("\n🚀 Starting fine-tuning...")
print(f"   Epochs: 3 | Batch: {BATCH} | Grad Acc: {GRAD_ACC} | LoRA r: {LORA_R}")
trainer.train()

# ── 9. Save ───────────────────────────────────────────────
print("\n💾 Saving model...")
trainer.model.save_pretrained(str(OUTPUT_DIR))
tokenizer.save_pretrained(str(OUTPUT_DIR))

print(f"\n✅ Done! Model saved to: {OUTPUT_DIR}")
print("\n📋 To use the model:")
print(f"   from peft import PeftModel")
print(f"   from transformers import AutoModelForCausalLM, AutoTokenizer")
print(f"   base = AutoModelForCausalLM.from_pretrained('{MODEL_ID}', ...)")
print(f"   model = PeftModel.from_pretrained(base, '{OUTPUT_DIR}')")
