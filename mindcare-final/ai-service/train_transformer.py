#!/usr/bin/env python3
# ai-service/train_transformer.py
"""
Professional transformer fine-tuning for mental health NLP.

Supported models:
  --model arabert        → aubmindlab/bert-base-arabertv2       (Arabic)
  --model camelbert      → CAMeL-Lab/bert-base-arabic-camelbert-mix
  --model xlm            → xlm-roberta-base                     (multilingual)
  --model marbert        → UBC-NLP/MARBERTv2                    (Arabic dialects)

Usage:
  python train_transformer.py --model arabert --epochs 5 --batch 16
  python train_transformer.py --model xlm     --epochs 3 --batch 8 --fp16
"""

import os, sys, json, time, argparse
import numpy as np
import pandas as pd
from pathlib import Path
from dataclasses import dataclass

import torch
from torch.utils.data import Dataset, DataLoader
from transformers import (
    AutoTokenizer, AutoModelForSequenceClassification,
    TrainingArguments, Trainer, EarlyStoppingCallback,
    get_linear_schedule_with_warmup,
)
from sklearn.metrics import (
    accuracy_score, f1_score, classification_report,
    confusion_matrix,
)
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns

sys.path.insert(0, str(Path(__file__).parent / 'dataset_pipeline'))
from config import FINAL_DIR, LABELS, LABEL_NAMES, NUM_CLASSES, SEED

torch.manual_seed(SEED)
np.random.seed(SEED)

# ── Model registry ────────────────────────────────────────────────────
MODEL_REGISTRY = {
    "arabert":   "aubmindlab/bert-base-arabertv2",
    "camelbert": "CAMeL-Lab/bert-base-arabic-camelbert-mix",
    "xlm":       "xlm-roberta-base",
    "marbert":   "UBC-NLP/MARBERTv2",
    "bert":      "bert-base-multilingual-cased",
}

# ── Output paths ──────────────────────────────────────────────────────
MODELS_DIR  = Path(__file__).parent / "trained_models"
REPORTS_DIR = Path(__file__).parent / "reports"
MODELS_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(exist_ok=True)

# ══════════════════════════════════════════════════════════════════════
#  DATASET CLASS
# ══════════════════════════════════════════════════════════════════════
class EmotionDataset(Dataset):
    def __init__(self, df: pd.DataFrame, tokenizer, max_len: int = 128):
        self.texts  = df['text'].fillna('').tolist()
        self.labels = [LABELS[l] for l in df['label']]
        self.tok    = tokenizer
        self.max_len = max_len

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, idx):
        enc = self.tok(
            self.texts[idx],
            max_length     = self.max_len,
            padding        = 'max_length',
            truncation     = True,
            return_tensors = 'pt',
        )
        return {
            'input_ids':      enc['input_ids'].squeeze(),
            'attention_mask': enc['attention_mask'].squeeze(),
            'labels':         torch.tensor(self.labels[idx], dtype=torch.long),
        }


# ══════════════════════════════════════════════════════════════════════
#  METRICS
# ══════════════════════════════════════════════════════════════════════
def compute_metrics(eval_pred):
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=-1)
    return {
        "accuracy": accuracy_score(labels, preds),
        "f1_macro": f1_score(labels, preds, average='macro', zero_division=0),
        "f1_weighted": f1_score(labels, preds, average='weighted', zero_division=0),
    }


# ══════════════════════════════════════════════════════════════════════
#  TRAINING
# ══════════════════════════════════════════════════════════════════════
def train(args):
    model_name = MODEL_REGISTRY.get(args.model, args.model)
    run_name   = f"{args.model}_e{args.epochs}_b{args.batch}"
    output_dir = MODELS_DIR / run_name

    print(f"""
╔══════════════════════════════════════════════════════╗
║     TRANSFORMER FINE-TUNING                         ║
╠══════════════════════════════════════════════════════╣
║  Model:      {model_name[:38]:<38} ║
║  Epochs:     {args.epochs:<38} ║
║  Batch size: {args.batch:<38} ║
║  Max length: {args.max_len:<38} ║
║  FP16:       {str(args.fp16):<38} ║
║  Device:     {str(torch.device('cuda' if torch.cuda.is_available() else 'cpu')):<38} ║
╚══════════════════════════════════════════════════════╝
""")

    # ── Load data ───────────────────────────────────────────────────
    print("📂 Loading datasets...")
    train_df = pd.read_csv(FINAL_DIR / "train.csv")
    val_df   = pd.read_csv(FINAL_DIR / "val.csv")
    test_df  = pd.read_csv(FINAL_DIR / "test.csv")
    print(f"   Train: {len(train_df)} | Val: {len(val_df)} | Test: {len(test_df)}")

    # ── Tokenizer ───────────────────────────────────────────────────
    print(f"\n🔤 Loading tokenizer: {model_name}")
    tokenizer = AutoTokenizer.from_pretrained(model_name)

    train_ds = EmotionDataset(train_df, tokenizer, args.max_len)
    val_ds   = EmotionDataset(val_df,   tokenizer, args.max_len)
    test_ds  = EmotionDataset(test_df,  tokenizer, args.max_len)

    # ── Model ───────────────────────────────────────────────────────
    print(f"🤖 Loading model: {model_name}")
    model = AutoModelForSequenceClassification.from_pretrained(
        model_name,
        num_labels   = NUM_CLASSES,
        id2label     = {v: k for k, v in LABELS.items()},
        label2id     = LABELS,
        ignore_mismatched_sizes = True,
    )

    # Freeze first 6 layers for faster fine-tuning (optional)
    if args.freeze_base:
        print("   ❄️  Freezing first 6 encoder layers...")
        for i, layer in enumerate(model.bert.encoder.layer):
            if i < 6:
                for param in layer.parameters():
                    param.requires_grad = False

    # ── Class weights (handle imbalance) ────────────────────────────
    from sklearn.utils.class_weight import compute_class_weight
    class_weights = compute_class_weight(
        'balanced',
        classes = np.array(sorted(LABELS.values())),
        y       = [LABELS[l] for l in train_df['label']]
    )
    print(f"   ⚖️  Class weights: {dict(zip(LABEL_NAMES, class_weights.round(2)))}")

    # ── Training arguments ──────────────────────────────────────────
    training_args = TrainingArguments(
        output_dir             = str(output_dir),
        num_train_epochs       = args.epochs,
        per_device_train_batch_size = args.batch,
        per_device_eval_batch_size  = args.batch * 2,
        warmup_ratio           = 0.1,
        weight_decay           = 0.01,
        learning_rate          = args.lr,
        evaluation_strategy    = "epoch",
        save_strategy          = "epoch",
        load_best_model_at_end = True,
        metric_for_best_model  = "f1_weighted",
        greater_is_better      = True,
        fp16                   = args.fp16 and torch.cuda.is_available(),
        logging_steps          = 50,
        report_to              = "none",
        seed                   = SEED,
        dataloader_num_workers = 2,
        gradient_accumulation_steps = max(1, 32 // args.batch),
    )

    # ── Trainer ─────────────────────────────────────────────────────
    trainer = Trainer(
        model          = model,
        args           = training_args,
        train_dataset  = train_ds,
        eval_dataset   = val_ds,
        compute_metrics= compute_metrics,
        callbacks      = [EarlyStoppingCallback(early_stopping_patience=2)],
    )

    # ── Train ───────────────────────────────────────────────────────
    print(f"\n🚀 Training started...")
    t0 = time.time()
    trainer.train()
    elapsed = time.time() - t0
    print(f"   ✅ Training completed in {elapsed/60:.1f} minutes")

    # ── Evaluate on test set ─────────────────────────────────────────
    print("\n📊 Evaluating on test set...")
    test_results = trainer.predict(test_ds)
    preds  = np.argmax(test_results.predictions, axis=-1)
    labels = test_results.label_ids

    accuracy   = accuracy_score(labels, preds)
    f1_macro   = f1_score(labels, preds, average='macro',    zero_division=0)
    f1_weighted= f1_score(labels, preds, average='weighted', zero_division=0)

    # ── Full report ─────────────────────────────────────────────────
    id2label = {v: k for k, v in LABELS.items()}
    target_names = [id2label[i] for i in range(NUM_CLASSES)]
    report = classification_report(labels, preds, target_names=target_names, zero_division=0)

    print(f"""
╔══════════════════════════════════════════════════════╗
║     FINAL TEST RESULTS — {run_name:<26}║
╠══════════════════════════════════════════════════════╣
║  Accuracy:    {accuracy*100:>6.2f}%                            ║
║  F1 Macro:    {f1_macro*100:>6.2f}%                            ║
║  F1 Weighted: {f1_weighted*100:>6.2f}%                            ║
╚══════════════════════════════════════════════════════╝

Per-class breakdown:
{report}""")

    # ── Confusion matrix ─────────────────────────────────────────────
    cm = confusion_matrix(labels, preds)
    plt.figure(figsize=(10, 8))
    sns.heatmap(cm, annot=True, fmt='d', cmap='Purples',
                xticklabels=target_names, yticklabels=target_names)
    plt.title(f'Confusion Matrix — {run_name}\nAccuracy: {accuracy*100:.2f}%')
    plt.ylabel('True Label')
    plt.xlabel('Predicted Label')
    plt.tight_layout()
    cm_path = REPORTS_DIR / f"confusion_matrix_{run_name}.png"
    plt.savefig(cm_path, dpi=150)
    print(f"  📊 Confusion matrix saved → {cm_path}")

    # ── Save model ───────────────────────────────────────────────────
    final_path = MODELS_DIR / f"emotion_classifier_{args.model}"
    trainer.save_model(str(final_path))
    tokenizer.save_pretrained(str(final_path))

    # Save metadata
    meta = {
        "model_name":       model_name,
        "run_name":         run_name,
        "accuracy":         round(accuracy, 4),
        "f1_macro":         round(f1_macro, 4),
        "f1_weighted":      round(f1_weighted, 4),
        "num_classes":      NUM_CLASSES,
        "labels":           LABELS,
        "train_samples":    len(train_df),
        "epochs":           args.epochs,
        "batch_size":       args.batch,
        "max_len":          args.max_len,
        "training_minutes": round(elapsed / 60, 1),
    }
    with open(final_path / "training_meta.json", 'w') as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)

    print(f"\n  ✅ Model saved → {final_path}")
    print(f"  ✅ Metadata   → {final_path}/training_meta.json")

    # ── Check if target accuracy reached ─────────────────────────────
    if accuracy >= 0.88:
        print(f"\n  🎯 TARGET REACHED: {accuracy*100:.2f}% ≥ 88%  ✅")
    else:
        gap = 0.88 - accuracy
        print(f"\n  ⚠️  Gap to target: {gap*100:.2f}%")
        print("  Suggestions to improve:")
        print("    1. Try xlm-roberta-base (multilingual)")
        print("    2. Increase epochs to 8–10")
        print("    3. Add more data via augmentation")
        print("    4. Lower learning rate to 1e-5")

    return accuracy, final_path


# ══════════════════════════════════════════════════════════════════════
#  CLI
# ══════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fine-tune transformer for emotion detection")
    parser.add_argument('--model',       default='arabert', choices=list(MODEL_REGISTRY.keys()))
    parser.add_argument('--epochs',      type=int,   default=5)
    parser.add_argument('--batch',       type=int,   default=16)
    parser.add_argument('--max-len',     type=int,   default=128, dest='max_len')
    parser.add_argument('--lr',          type=float, default=2e-5)
    parser.add_argument('--fp16',        action='store_true', help='Use mixed precision (GPU only)')
    parser.add_argument('--freeze-base', action='store_true', dest='freeze_base')
    args = parser.parse_args()

    accuracy, saved_path = train(args)
