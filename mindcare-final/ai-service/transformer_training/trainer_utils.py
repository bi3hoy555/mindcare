# transformer_training/trainer_utils.py
"""
Reusable utilities: seeds, checkpoints, scheduler, early stopping, logging.
"""

import os, json, logging, random, time
from pathlib import Path
from typing import Optional
import numpy as np
import torch
from transformers import get_linear_schedule_with_warmup
from contextlib import nullcontext

logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════════
#  REPRODUCIBILITY
# ══════════════════════════════════════════════════════════════════════
def set_seed(seed: int = 42):
    """Set all random seeds for full reproducibility."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    # Deterministic algorithms (slight speed trade-off)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark     = False
    os.environ['PYTHONHASHSEED']        = str(seed)
    logger.info(f"Seeds set to {seed}")


# ══════════════════════════════════════════════════════════════════════
#  DEVICE SETUP
# ══════════════════════════════════════════════════════════════════════
def get_device() -> torch.device:
    """Auto-detect best available device."""
    if torch.cuda.is_available():
        device = torch.device("cuda")
        gpu    = torch.cuda.get_device_name(0)
        vram   = torch.cuda.get_device_properties(0).total_memory / 1e9
        logger.info(f"GPU: {gpu} ({vram:.1f} GB VRAM)")
    else:
        device = torch.device("cpu")
        logger.warning("No GPU found — training on CPU (SLOW)")
    return device


def get_vram_gb() -> float:
    if not torch.cuda.is_available():
        return 0.0
    return torch.cuda.get_device_properties(0).total_memory / 1e9


# ══════════════════════════════════════════════════════════════════════
#  LEARNING RATE SCHEDULER
# ══════════════════════════════════════════════════════════════════════
def build_scheduler(optimizer, num_training_steps: int,
                    warmup_ratio: float = 0.1):
    """
    Linear LR with warmup.
    - Warmup prevents large gradient updates at the start
    - Linear decay avoids learning rate collapse
    """
    warmup_steps = int(num_training_steps * warmup_ratio)
    scheduler    = get_linear_schedule_with_warmup(
        optimizer,
        num_warmup_steps   = warmup_steps,
        num_training_steps = num_training_steps,
    )
    logger.info(f"Scheduler: warmup {warmup_steps} / {num_training_steps} steps")
    return scheduler


# ══════════════════════════════════════════════════════════════════════
#  EARLY STOPPING
# ══════════════════════════════════════════════════════════════════════
class EarlyStopping:
    """
    Stops training when a monitored metric stops improving.

    Detects overfitting by watching:
      val_loss increasing while train_loss decreasing = OVERFIT
      val_f1 plateauing while train_f1 still rises   = OVERFIT
    """

    def __init__(self, patience: int = 3, min_delta: float = 0.001,
                 mode: str = 'max'):
        self.patience    = patience
        self.min_delta   = min_delta
        self.mode        = mode           # 'max' for F1, 'min' for loss
        self.best_value  = float('-inf') if mode == 'max' else float('inf')
        self.counter     = 0
        self.best_epoch  = 0
        self.should_stop = False

    def step(self, value: float, epoch: int) -> bool:
        """Returns True if training should stop."""
        improved = (
            (self.mode == 'max' and value > self.best_value + self.min_delta) or
            (self.mode == 'min' and value < self.best_value - self.min_delta)
        )

        if improved:
            self.best_value = value
            self.best_epoch = epoch
            self.counter    = 0
            logger.info(f"  ✅ New best: {value:.4f} at epoch {epoch}")
        else:
            self.counter += 1
            logger.info(f"  ⏳ No improvement ({self.counter}/{self.patience})")

        if self.counter >= self.patience:
            self.should_stop = True
            logger.warning(f"  🛑 Early stopping at epoch {epoch}. "
                           f"Best was {self.best_value:.4f} at epoch {self.best_epoch}")

        return self.should_stop


# ══════════════════════════════════════════════════════════════════════
#  CHECKPOINT MANAGER
# ══════════════════════════════════════════════════════════════════════
class CheckpointManager:
    """Saves and loads model checkpoints with metadata."""

    def __init__(self, checkpoint_dir: str, experiment_name: str,
                 save_best_only: bool = True):
        self.dir           = Path(checkpoint_dir) / experiment_name
        self.save_best_only = save_best_only
        self.dir.mkdir(parents=True, exist_ok=True)
        self.best_metric   = float('-inf')
        self.history       = []

    def save(self, model, tokenizer, optimizer, scheduler,
             epoch: int, metrics: dict, is_best: bool = False):
        """Save checkpoint with full state."""
        meta = {
            "epoch":   epoch,
            "metrics": metrics,
            "is_best": is_best,
            "timestamp": time.strftime('%Y-%m-%d %H:%M:%S'),
        }

        if self.save_best_only and not is_best:
            return

        # Save model + tokenizer
        save_path = self.dir / f"epoch_{epoch:02d}"
        model.save_pretrained(str(save_path))
        tokenizer.save_pretrained(str(save_path))

        # Save optimizer/scheduler state
        torch.save({
            "optimizer":  optimizer.state_dict(),
            "scheduler":  scheduler.state_dict() if scheduler else None,
            "epoch":      epoch,
            "metrics":    metrics,
        }, save_path / "training_state.pt")

        # Save metadata
        with open(save_path / "meta.json", 'w') as f:
            json.dump(meta, f, indent=2, ensure_ascii=False)

        self.history.append(meta)

        if is_best:
            # Symlink/copy best model
            best_path = self.dir / "best_model"
            if best_path.exists():
                import shutil
                shutil.rmtree(best_path)
            model.save_pretrained(str(best_path))
            tokenizer.save_pretrained(str(best_path))
            with open(best_path / "meta.json", 'w') as f:
                json.dump(meta, f, indent=2, ensure_ascii=False)
            logger.info(f"  💾 Best model saved → {best_path}")

        # Save full history
        with open(self.dir / "training_history.json", 'w') as f:
            json.dump(self.history, f, indent=2)

    def load_best(self):
        """Returns path to best saved model."""
        best_path = self.dir / "best_model"
        if not best_path.exists():
            raise FileNotFoundError(f"No best model found at {best_path}")
        return str(best_path)

    def resume_from_latest(self):
        """Returns (epoch, state_dict) for resuming training."""
        checkpoints = sorted(self.dir.glob("epoch_*/training_state.pt"))
        if not checkpoints:
            return 0, None
        latest = checkpoints[-1]
        state  = torch.load(latest, map_location='cpu')
        logger.info(f"  ↩️  Resuming from epoch {state['epoch']}")
        return state["epoch"], state


# ══════════════════════════════════════════════════════════════════════
#  TRAINING LOGGER
# ══════════════════════════════════════════════════════════════════════
class TrainingLogger:
    """Logs metrics to console, file, and TensorBoard."""

    def __init__(self, log_dir: str, experiment_name: str,
                 use_tensorboard: bool = True):
        self.exp_name    = experiment_name
        self.log_file    = Path(log_dir) / f"{experiment_name}.log"
        self.history     = {"train": [], "val": []}
        self.tb_writer   = None

        # File + console logging
        logging.basicConfig(
            level   = logging.INFO,
            format  = '%(asctime)s | %(levelname)s | %(message)s',
            handlers= [
                logging.FileHandler(self.log_file),
                logging.StreamHandler(),
            ]
        )

        # TensorBoard
        if use_tensorboard:
            try:
                from torch.utils.tensorboard import SummaryWriter
                tb_path = Path(log_dir) / "tensorboard" / experiment_name
                self.tb_writer = SummaryWriter(str(tb_path))
                logger.info(f"  📊 TensorBoard: tensorboard --logdir {tb_path}")
            except ImportError:
                logger.warning("TensorBoard not available. pip install tensorboard")

    def log_step(self, step: int, loss: float, lr: float):
        if self.tb_writer:
            self.tb_writer.add_scalar("Train/Loss",    loss, step)
            self.tb_writer.add_scalar("Train/LR",      lr,   step)

    def log_epoch(self, epoch: int, train_metrics: dict, val_metrics: dict):
        self.history["train"].append({"epoch": epoch, **train_metrics})
        self.history["val"].append({"epoch": epoch, **val_metrics})

        logger.info(f"\n{'─'*55}")
        logger.info(f"  Epoch {epoch} Summary:")
        logger.info(f"  Train — Loss: {train_metrics.get('loss', 0):.4f}  "
                    f"F1: {train_metrics.get('f1_weighted', 0):.4f}")
        logger.info(f"  Val   — Loss: {val_metrics.get('loss', 0):.4f}  "
                    f"Acc: {val_metrics.get('accuracy', 0):.4f}  "
                    f"F1: {val_metrics.get('f1_weighted', 0):.4f}")

        # Detect overfitting
        if len(self.history["train"]) >= 2:
            train_loss_delta = (self.history["train"][-1].get("loss", 0) -
                                self.history["train"][-2].get("loss", 0))
            val_loss_delta   = (self.history["val"][-1].get("loss", 0) -
                                self.history["val"][-2].get("loss", 0))
            if train_loss_delta < -0.01 and val_loss_delta > 0.02:
                logger.warning("  ⚠️  OVERFITTING SIGNAL: train↓ but val↑")

        if self.tb_writer:
            for key, val in val_metrics.items():
                self.tb_writer.add_scalar(f"Val/{key}", val, epoch)
            for key, val in train_metrics.items():
                self.tb_writer.add_scalar(f"Train/{key}", val, epoch)

    def save_history(self, path: str):
        with open(path, 'w') as f:
            json.dump(self.history, f, indent=2)

    def close(self):
        if self.tb_writer:
            self.tb_writer.close()


# ══════════════════════════════════════════════════════════════════════
#  AMP (Mixed Precision) SCALER
# ══════════════════════════════════════════════════════════════════════
def get_scaler(fp16: bool):
    """Returns GradScaler for fp16 or None for fp32."""
    if fp16 and torch.cuda.is_available():
        from torch.cuda.amp import GradScaler
        return GradScaler()
    return None


def autocast_context(fp16: bool):
    """Returns appropriate autocast context."""
    if fp16 and torch.cuda.is_available():
        from torch.cuda.amp import autocast
        return autocast()
    return nullcontext()


# ══════════════════════════════════════════════════════════════════════
#  UTILITY
# ══════════════════════════════════════════════════════════════════════
def count_parameters(model) -> tuple[int, int]:
    """Returns (total_params, trainable_params)."""
    total     = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    return total, trainable


def format_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    if h > 0:
        return f"{h}h {m}m {s}s"
    elif m > 0:
        return f"{m}m {s}s"
    return f"{s}s"
