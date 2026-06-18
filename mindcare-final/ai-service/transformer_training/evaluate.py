#!/usr/bin/env python3
# transformer_training/evaluate.py
"""
Standalone evaluation on any saved checkpoint.

Usage:
  python evaluate.py --model-path checkpoints/run_01/best_model
  python evaluate.py --model-path checkpoints/run_01/best_model --split test
  python evaluate.py --model-path checkpoints/run_01/best_model --crisis-threshold 0.25
"""

import sys, argparse, json, logging
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from torch.utils.data import DataLoader

sys.path.insert(0, str(Path(__file__).parent))
from config import TrainingConfig, LABELS, LABEL_NAMES, NUM_CLASSES, DATA_DIR, REPORT_DIR
from dataset import EmotionDataset, DynamicPaddingCollator
from metrics import compute_all_metrics, generate_full_report, plot_confusion_matrix
from trainer_utils import get_device, autocast_context, set_seed

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(message)s')


# ══════════════════════════════════════════════════════════════════════
#  EVALUATOR
# ══════════════════════════════════════════════════════════════════════
class ModelEvaluator:
    """
    Loads a saved model and runs comprehensive evaluation.
    Produces: classification_report.txt, confusion_matrix.png, metrics.json
    """

    def __init__(self, model_path: str, device: torch.device):
        self.model_path = Path(model_path)
        self.device     = device

        # Load tokenizer + model
        print(f"\n🔍 Loading model from: {model_path}")
        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model     = AutoModelForSequenceClassification.from_pretrained(
            model_path,
            num_labels = NUM_CLASSES,
        )
        self.model.to(device)
        self.model.eval()

        # Load training metadata if available
        meta_path = self.model_path / "meta.json"
        self.meta = {}
        if meta_path.exists():
            with open(meta_path) as f:
                self.meta = json.load(f)
            print(f"   Model from epoch {self.meta.get('epoch','?')}")
            val_metrics = self.meta.get('metrics', {})
            if val_metrics:
                print(f"   Val F1 at save: {val_metrics.get('val_f1_weighted', val_metrics.get('f1_weighted', 'N/A'))}")

    @torch.no_grad()
    def predict_dataloader(
        self,
        loader:           DataLoader,
        crisis_threshold: float = 0.35,
        fp16:             bool  = True,
    ) -> tuple[list, list, np.ndarray]:
        """Run inference on a DataLoader. Returns (y_true, y_pred, y_probs)."""
        all_true  = []
        all_pred  = []
        all_probs = []

        from contextlib import nullcontext
        ctx = torch.cuda.amp.autocast() if (fp16 and torch.cuda.is_available()) else nullcontext()

        for batch in loader:
            input_ids  = batch["input_ids"].to(self.device, non_blocking=True)
            attn_mask  = batch["attention_mask"].to(self.device, non_blocking=True)
            labels     = batch["labels"].cpu().numpy().tolist()

            with ctx:
                outputs = self.model(input_ids=input_ids, attention_mask=attn_mask)

            probs = torch.softmax(outputs.logits, dim=-1).cpu().numpy()
            preds = probs.argmax(axis=-1).tolist()

            # Apply crisis threshold
            crisis_idx = LABELS.get("crisis", 7)
            for i in range(len(preds)):
                if probs[i][crisis_idx] >= crisis_threshold:
                    preds[i] = crisis_idx

            all_true.extend(labels)
            all_pred.extend(preds)
            all_probs.extend(probs.tolist())

        return all_true, all_pred, np.array(all_probs)

    def evaluate(
        self,
        data_path:        str,
        split_name:       str  = "test",
        batch_size:       int  = 32,
        max_len:          int  = 128,
        crisis_threshold: float = 0.35,
        save_report:      bool = True,
    ) -> dict:
        """Full evaluation on a dataset split."""

        df       = pd.read_csv(data_path)
        dataset  = EmotionDataset(df, self.tokenizer, max_len)
        collator = DynamicPaddingCollator(self.tokenizer)
        loader   = DataLoader(
            dataset, batch_size=batch_size, shuffle=False,
            collate_fn=collator, num_workers=2,
            pin_memory=torch.cuda.is_available()
        )

        print(f"\n📊 Evaluating on {split_name} ({len(dataset)} samples)...")

        y_true, y_pred, y_probs = self.predict_dataloader(loader, crisis_threshold)

        exp_name = f"{self.model_path.parent.name}_{split_name}"

        if save_report:
            metrics = generate_full_report(
                y_true, y_pred, y_probs,
                report_dir      = str(REPORT_DIR),
                experiment_name = exp_name,
                crisis_threshold= crisis_threshold,
            )
        else:
            metrics = compute_all_metrics(y_true, y_pred, y_probs, crisis_threshold)

        return metrics

    def error_analysis(
        self, data_path: str, batch_size: int = 32, max_len: int = 128
    ) -> pd.DataFrame:
        """
        Returns a DataFrame of misclassified samples for manual review.
        Particularly useful for understanding crisis misses.
        """
        df       = pd.read_csv(data_path)
        dataset  = EmotionDataset(df, self.tokenizer, max_len)
        collator = DynamicPaddingCollator(self.tokenizer)
        loader   = DataLoader(dataset, batch_size=batch_size, shuffle=False, collate_fn=collator)

        y_true, y_pred, y_probs = self.predict_dataloader(loader)

        df_eval = df.copy().reset_index(drop=True)
        df_eval = df_eval.iloc[:len(y_true)].copy()
        df_eval["true_label"] = [LABEL_NAMES[i] for i in y_true]
        df_eval["pred_label"] = [LABEL_NAMES[i] for i in y_pred]
        df_eval["correct"]    = df_eval["true_label"] == df_eval["pred_label"]
        df_eval["confidence"] = [round(float(y_probs[i][y_pred[i]]), 4) for i in range(len(y_pred))]
        df_eval["crisis_prob"]= [round(float(y_probs[i][LABELS["crisis"]]), 4) for i in range(len(y_pred))]

        errors = df_eval[~df_eval["correct"]].sort_values("confidence")

        print(f"\n── Error Analysis ({len(errors)} / {len(df_eval)} misclassified) ──")

        # Crisis misses (most critical)
        crisis_misses = errors[errors["true_label"] == "crisis"]
        if len(crisis_misses) > 0:
            print(f"\n  ⚠️  CRISIS MISSES: {len(crisis_misses)}")
            for _, row in crisis_misses.iterrows():
                print(f"    Text: {row['text'][:60]}...")
                print(f"    Predicted as: {row['pred_label']} (confidence: {row['confidence']:.2%})")
                print(f"    Crisis prob: {row['crisis_prob']:.2%}\n")

        return errors


# ══════════════════════════════════════════════════════════════════════
#  CLI
# ══════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--model-path',       required=True, dest='model_path')
    parser.add_argument('--split',            default='test', choices=['train','val','test'])
    parser.add_argument('--data-path',        default=None,  dest='data_path')
    parser.add_argument('--batch',            type=int,   default=32)
    parser.add_argument('--max-len',          type=int,   default=128, dest='max_len')
    parser.add_argument('--crisis-threshold', type=float, default=0.35, dest='crisis_threshold')
    parser.add_argument('--error-analysis',   action='store_true', dest='error_analysis')
    parser.add_argument('--seed',             type=int,   default=42)
    args = parser.parse_args()

    set_seed(args.seed)
    device = get_device()

    evaluator = ModelEvaluator(args.model_path, device)

    data_path = args.data_path or str(DATA_DIR / f"{args.split}.csv")

    metrics = evaluator.evaluate(
        data_path        = data_path,
        split_name       = args.split,
        batch_size       = args.batch,
        max_len          = args.max_len,
        crisis_threshold = args.crisis_threshold,
    )

    if args.error_analysis:
        errors = evaluator.error_analysis(data_path, args.batch, args.max_len)
        err_path = REPORT_DIR / f"error_analysis_{args.split}.csv"
        errors.to_csv(err_path, index=False, encoding='utf-8-sig')
        print(f"\n  ✅ Error analysis saved → {err_path}")
