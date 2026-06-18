#!/usr/bin/env python3
# transformer_training/train.py
"""
Main training script — production-grade fine-tuning loop.

Features:
  ✅ Mixed precision (fp16)
  ✅ Gradient accumulation (effective batch > GPU memory)
  ✅ Early stopping with overfitting detection
  ✅ Learning rate warmup + linear decay
  ✅ Gradient clipping (prevents exploding gradients)
  ✅ Checkpoint saving (best model only)
  ✅ TensorBoard logging
  ✅ Resume from checkpoint
  ✅ Full reproducibility

Usage:
  python train.py --vram 8gb
  python train.py --model camelbert --epochs 5 --lr 2e-5
  python train.py --model xlm --vram 6gb --resume
  python train.py --model camelbert --freeze-layers 6 --epochs 8
"""

import sys, os, argparse, time, logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import torch
import numpy as np
from torch.optim import AdamW
from transformers import AutoTokenizer

from config import TrainingConfig, LABELS, LABEL_NAMES, NUM_CLASSES, REPORT_DIR
from dataset import build_dataloaders, compute_class_weights
from model import build_model
from metrics import compute_all_metrics, generate_full_report
from trainer_utils import (
    set_seed, get_device, get_vram_gb,
    build_scheduler, EarlyStopping,
    CheckpointManager, TrainingLogger,
    get_scaler, autocast_context,
    count_parameters, format_time,
)

logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════════
#  SINGLE EPOCH TRAINING
# ══════════════════════════════════════════════════════════════════════
def train_epoch(
    model, loader, optimizer, scheduler,
    scaler, device, cfg, global_step, tb_logger,
) -> dict:
    model.train()
    total_loss  = 0.0
    all_preds   = []
    all_labels  = []
    steps       = 0
    t0          = time.time()

    optimizer.zero_grad()

    for batch_idx, batch in enumerate(loader):
        input_ids  = batch["input_ids"].to(device, non_blocking=True)
        attn_mask  = batch["attention_mask"].to(device, non_blocking=True)
        labels     = batch["labels"].to(device, non_blocking=True)

        # Mixed precision forward pass
        with autocast_context(cfg.fp16):
            out  = model(input_ids, attn_mask, labels)
            loss = out["loss"] / cfg.grad_accum_steps   # scale for accumulation

        # Backward pass
        if scaler:
            scaler.scale(loss).backward()
        else:
            loss.backward()

        # Gradient accumulation — only update every N steps
        is_update_step = (batch_idx + 1) % cfg.grad_accum_steps == 0

        if is_update_step:
            if scaler:
                # Unscale before clipping (required for fp16)
                scaler.unscale_(optimizer)

            # Gradient clipping: prevents explosive updates
            torch.nn.utils.clip_grad_norm_(model.parameters(), cfg.max_grad_norm)

            if scaler:
                scaler.step(optimizer)
                scaler.update()
            else:
                optimizer.step()

            scheduler.step()
            optimizer.zero_grad()
            global_step += 1

            # Log every N steps
            if global_step % cfg.log_every_n_steps == 0:
                lr = scheduler.get_last_lr()[0]
                tb_logger.log_step(global_step, loss.item() * cfg.grad_accum_steps, lr)

        # Accumulate metrics
        total_loss += loss.item() * cfg.grad_accum_steps
        preds = out["logits"].argmax(dim=-1).detach().cpu().numpy()
        all_preds.extend(preds.tolist())
        all_labels.extend(labels.cpu().numpy().tolist())
        steps += 1

    # Epoch metrics
    avg_loss    = total_loss / steps
    metrics     = compute_all_metrics(all_labels, all_preds)
    elapsed     = time.time() - t0

    return {
        "loss":        round(avg_loss, 4),
        "accuracy":    metrics["accuracy"],
        "f1_weighted": metrics["f1_weighted"],
        "f1_macro":    metrics["f1_macro"],
        "time":        format_time(elapsed),
    }, global_step


# ══════════════════════════════════════════════════════════════════════
#  EVALUATION PASS
# ══════════════════════════════════════════════════════════════════════
@torch.no_grad()
def evaluate_epoch(
    model, loader, device, cfg,
    crisis_threshold: float = 0.35,
) -> tuple[dict, list, list, np.ndarray]:
    """Returns (metrics, y_true, y_pred, y_probs)."""
    model.eval()
    total_loss = 0.0
    all_preds  = []
    all_labels = []
    all_probs  = []
    steps      = 0

    for batch in loader:
        input_ids = batch["input_ids"].to(device, non_blocking=True)
        attn_mask = batch["attention_mask"].to(device, non_blocking=True)
        labels    = batch["labels"].to(device, non_blocking=True)

        with autocast_context(cfg.fp16):
            out = model(input_ids, attn_mask, labels)

        total_loss += out["loss"].item()
        probs  = out["probabilities"].detach().cpu().numpy()
        preds  = probs.argmax(axis=-1)

        all_probs.extend(probs.tolist())
        all_preds.extend(preds.tolist())
        all_labels.extend(labels.cpu().numpy().tolist())
        steps += 1

    avg_loss = total_loss / steps
    y_probs  = np.array(all_probs)
    metrics  = compute_all_metrics(all_labels, all_preds, y_probs, crisis_threshold)
    metrics["loss"] = round(avg_loss, 4)

    return metrics, all_labels, all_preds, y_probs


# ══════════════════════════════════════════════════════════════════════
#  MAIN TRAINING FUNCTION
# ══════════════════════════════════════════════════════════════════════
def train(cfg: TrainingConfig):
    """Full training pipeline."""

    print(f"""
╔══════════════════════════════════════════════════════════╗
║   MENTAL HEALTH NLP — TRANSFORMER FINE-TUNING           ║
╠══════════════════════════════════════════════════════════╣
║   {cfg}
╚══════════════════════════════════════════════════════════╝
""")

    # ── Setup ─────────────────────────────────────────────────────
    set_seed(cfg.seed)
    device  = get_device()
    vram_gb = get_vram_gb()
    scaler  = get_scaler(cfg.fp16)

    tb_logger = TrainingLogger(cfg.log_dir, cfg.experiment_name, cfg.use_tensorboard)
    ckpt_mgr  = CheckpointManager(cfg.checkpoint_dir, cfg.experiment_name, cfg.save_best_only)
    early_stp = EarlyStopping(cfg.early_stop_patience, cfg.early_stop_min_delta, mode='max')

    # ── Tokenizer ─────────────────────────────────────────────────
    print(f"\n📝 Loading tokenizer: {cfg.model_name}")
    tokenizer = AutoTokenizer.from_pretrained(cfg.model_name)

    # ── Data ──────────────────────────────────────────────────────
    print("📂 Building dataloaders...")
    train_loader, val_loader, test_loader = build_dataloaders(
        cfg.train_path, cfg.val_path, cfg.test_path, tokenizer, cfg
    )
    steps_per_epoch   = len(train_loader) // cfg.grad_accum_steps
    total_steps       = steps_per_epoch * cfg.num_epochs

    # ── Class weights ──────────────────────────────────────────────
    class_weights = None
    if cfg.use_class_weights:
        class_weights = compute_class_weights(
            cfg.train_path, crisis_weight_mul=cfg.crisis_weight_mul, device=device
        )

    # ── Model ─────────────────────────────────────────────────────
    print(f"\n🤖 Building model: {cfg.model_name}")
    model = build_model(cfg, class_weights)
    model = model.to(device)

    total_params, trainable_params = count_parameters(model)
    print(f"   Parameters: {total_params/1e6:.1f}M total | {trainable_params/1e6:.1f}M trainable")

    if vram_gb > 0:
        torch.cuda.empty_cache()
        used_vram = torch.cuda.memory_allocated() / 1e9
        print(f"   VRAM after model load: {used_vram:.1f} / {vram_gb:.1f} GB")

    # ── Optimizer ─────────────────────────────────────────────────
    # Separate LR for backbone vs head (head can use higher LR)
    no_decay = ["bias", "LayerNorm.weight"]
    param_groups = [
        {
            "params":       [p for n, p in model.backbone.named_parameters()
                             if not any(nd in n for nd in no_decay)],
            "weight_decay": cfg.weight_decay,
            "lr":           cfg.learning_rate,
        },
        {
            "params":       [p for n, p in model.backbone.named_parameters()
                             if any(nd in n for nd in no_decay)],
            "weight_decay": 0.0,
            "lr":           cfg.learning_rate,
        },
        {
            "params":       model.classifier.parameters(),
            "weight_decay": cfg.weight_decay,
            "lr":           cfg.learning_rate * 10,   # 10× LR for head
        },
    ]

    optimizer = AdamW(param_groups, eps=cfg.adam_epsilon)
    scheduler = build_scheduler(optimizer, total_steps, cfg.warmup_ratio)

    # ── Resume from checkpoint ────────────────────────────────────
    start_epoch = 1
    resume_epoch, resume_state = ckpt_mgr.resume_from_latest()
    if resume_state:
        optimizer.load_state_dict(resume_state["optimizer"])
        if resume_state["scheduler"]:
            scheduler.load_state_dict(resume_state["scheduler"])
        start_epoch = resume_epoch + 1
        print(f"\n↩️  Resumed from epoch {resume_epoch}")

    print(f"\n   Steps/epoch: {steps_per_epoch} | Total steps: {total_steps}")
    print(f"   Effective batch: {cfg.effective_batch_size}")
    print(f"\n{'═'*56}")
    print(f"  {'Epoch':<8} {'Train Loss':<13} {'Val Loss':<12} {'Acc':<9} {'F1-W':<9} {'F1-M':<8}")
    print(f"{'─'*56}")

    # ══════════════════════════════════════════════════════════════
    #  TRAINING LOOP
    # ══════════════════════════════════════════════════════════════
    global_step  = 0
    best_val_f1  = 0.0

    for epoch in range(start_epoch, cfg.num_epochs + 1):
        # ── Train ──────────────────────────────────────────────
        train_metrics, global_step = train_epoch(
            model, train_loader, optimizer, scheduler,
            scaler, device, cfg, global_step, tb_logger
        )

        # ── Validate ───────────────────────────────────────────
        val_metrics, y_true, y_pred, y_probs = evaluate_epoch(
            model, val_loader, device, cfg, cfg.crisis_threshold
        )

        # ── Log ────────────────────────────────────────────────
        tb_logger.log_epoch(epoch, train_metrics, val_metrics)

        print(f"  {epoch:<8} "
              f"{train_metrics['loss']:<13.4f} "
              f"{val_metrics['loss']:<12.4f} "
              f"{val_metrics['accuracy']*100:<9.2f} "
              f"{val_metrics['f1_weighted']*100:<9.2f} "
              f"{val_metrics['f1_macro']*100:<8.2f}")

        # Crisis recall warning
        crisis_recall = val_metrics.get("critical_analysis", {}).get("crisis", {}).get("recall", 0)
        if crisis_recall < 0.75:
            print(f"  ⚠️  Crisis recall LOW: {crisis_recall:.2%} — consider adjusting threshold")

        # ── Save checkpoint ─────────────────────────────────────
        is_best = val_metrics["f1_weighted"] > best_val_f1
        if is_best:
            best_val_f1 = val_metrics["f1_weighted"]

        ckpt_mgr.save(
            model.backbone, tokenizer, optimizer, scheduler,
            epoch = epoch,
            metrics = {**train_metrics, **{f"val_{k}": v for k, v in val_metrics.items()}},
            is_best = is_best,
        )

        # ── Early stopping ──────────────────────────────────────
        monitor_val = val_metrics[cfg.early_stop_metric.replace("val_", "")]
        if early_stp.step(monitor_val, epoch):
            print(f"\n  🛑 Early stopping at epoch {epoch}")
            break

    print(f"\n{'═'*56}")
    print(f"  Training complete! Best val F1: {best_val_f1*100:.2f}%")

    # ══════════════════════════════════════════════════════════════
    #  FINAL TEST EVALUATION
    # ══════════════════════════════════════════════════════════════
    print(f"\n{'═'*56}")
    print("  Loading best model for final test evaluation...")

    try:
        best_path = ckpt_mgr.load_best()
        from model import EmotionClassifier
        best_tokenizer = AutoTokenizer.from_pretrained(best_path)
        best_model     = build_model(cfg, class_weights)

        # Reload best weights
        from transformers import AutoModelForSequenceClassification
        best_backbone  = AutoModelForSequenceClassification.from_pretrained(best_path)
        best_model.backbone = best_backbone
        best_model = best_model.to(device)

        _, test_loader_final, _ = build_dataloaders(
            cfg.train_path, cfg.val_path, cfg.test_path, best_tokenizer, cfg
        )

        test_metrics, yt, yp, yprob = evaluate_epoch(
            best_model, test_loader, device, cfg, cfg.crisis_threshold
        )
    except Exception as e:
        logger.warning(f"Could not load best model: {e} — using current model")
        test_metrics, yt, yp, yprob = evaluate_epoch(
            model, test_loader, device, cfg, cfg.crisis_threshold
        )

    # Generate full report
    generate_full_report(
        y_true    = yt,
        y_pred    = yp,
        y_probs   = yprob,
        report_dir= str(REPORT_DIR),
        experiment_name = cfg.experiment_name,
        crisis_threshold= cfg.crisis_threshold,
    )

    tb_logger.save_history(str(Path(cfg.log_dir) / f"{cfg.experiment_name}_history.json"))
    tb_logger.close()

    return test_metrics


# ══════════════════════════════════════════════════════════════════════
#  CLI
# ══════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fine-tune transformer for emotion detection")

    # Model
    parser.add_argument('--model',    default='camelbert',
                        choices=['camelbert','marbert','arabert','xlm','deberta'],
                        help='Model to fine-tune')
    # VRAM preset (overrides manual settings)
    parser.add_argument('--vram',     default=None, choices=['6gb','8gb','16gb'],
                        help='VRAM preset — sets batch/accumulation automatically')

    # Training
    parser.add_argument('--epochs',   type=int,   default=5)
    parser.add_argument('--batch',    type=int,   default=16)
    parser.add_argument('--lr',       type=float, default=2e-5)
    parser.add_argument('--accum',    type=int,   default=2,
                        help='Gradient accumulation steps')

    # Regularization
    parser.add_argument('--smoothing',type=float, default=0.1,
                        help='Label smoothing factor')
    parser.add_argument('--dropout',  type=float, default=0.2,
                        help='Classifier dropout')

    # Hardware
    parser.add_argument('--fp16',     action='store_true', default=True)
    parser.add_argument('--no-fp16',  action='store_false', dest='fp16')
    parser.add_argument('--grad-ckpt',action='store_true', dest='gradient_checkpointing',
                        help='Enable gradient checkpointing (saves VRAM)')

    # Features
    parser.add_argument('--resume',   action='store_true',
                        help='Resume from latest checkpoint')
    parser.add_argument('--freeze-layers', type=int, default=0, dest='freeze_layers',
                        help='Freeze first N backbone layers')
    parser.add_argument('--crisis-threshold', type=float, default=0.35,
                        dest='crisis_threshold',
                        help='Probability threshold for crisis class (lower=more sensitive)')

    # Experiment
    parser.add_argument('--name',     default=None,
                        help='Experiment name (default: auto-generated)')

    args = parser.parse_args()

    # Build config
    cfg = TrainingConfig(
        model_key            = args.model,
        num_epochs           = args.epochs,
        train_batch_size     = args.batch,
        learning_rate        = args.lr,
        grad_accum_steps     = args.accum,
        label_smoothing      = args.smoothing,
        classifier_dropout   = args.dropout,
        fp16                 = args.fp16,
        gradient_checkpointing = args.gradient_checkpointing,
        crisis_threshold     = args.crisis_threshold,
    )

    # Apply VRAM preset if specified
    if args.vram:
        cfg.apply_vram_preset(args.vram)

    # Auto-generate experiment name
    import time as _t
    cfg.experiment_name = args.name or f"{args.model}_e{cfg.num_epochs}_{_t.strftime('%m%d_%H%M')}"

    # Run
    metrics = train(cfg)
