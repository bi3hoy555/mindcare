# transformer_training/dataset.py
"""
Efficient PyTorch Dataset with dynamic padding.
Dynamic padding = shorter sequences in same batch → less padding tokens
→ faster training + less memory waste.
"""

import torch
import pandas as pd
from torch.utils.data import Dataset, DataLoader
from transformers import PreTrainedTokenizerBase
from dataclasses import dataclass
from typing import Optional
import numpy as np
import logging

logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════════
#  DATASET CLASS
# ══════════════════════════════════════════════════════════════════════
class EmotionDataset(Dataset):
    """
    Tokenizes texts lazily (on __getitem__) to avoid OOM on large datasets.
    Supports language-aware loading for Arabic/English.
    """

    def __init__(
        self,
        df:        pd.DataFrame,
        tokenizer: PreTrainedTokenizerBase,
        max_len:   int = 128,
        text_col:  str = "text",
        label_col: str = "label",
        labels_map: dict = None,
    ):
        # Import here to avoid circular import
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).parent))
        from config import LABELS

        self.tokenizer  = tokenizer
        self.max_len    = max_len
        self.label_map  = labels_map or LABELS

        # Clean and validate
        df = df.copy().dropna(subset=[text_col, label_col])
        df = df[df[label_col].isin(self.label_map.keys())]
        df[text_col] = df[text_col].astype(str).str.strip()
        df = df[df[text_col].str.len() >= 5]

        self.texts  = df[text_col].tolist()
        self.labels = [self.label_map[l] for l in df[label_col].tolist()]
        self.langs  = df['lang'].tolist() if 'lang' in df.columns else ['auto'] * len(self.texts)

        logger.info(f"Dataset loaded: {len(self.texts)} samples")

    def __len__(self) -> int:
        return len(self.texts)

    def __getitem__(self, idx: int) -> dict:
        encoding = self.tokenizer(
            self.texts[idx],
            max_length     = self.max_len,
            truncation     = True,
            padding        = False,   # Dynamic padding handled by collator
            return_tensors = None,    # Return lists, not tensors (collator handles)
        )
        return {
            "input_ids":      encoding["input_ids"],
            "attention_mask": encoding["attention_mask"],
            "label":          self.labels[idx],
        }

    def get_label_distribution(self) -> dict:
        from collections import Counter
        from config import LABEL_NAMES
        counts = Counter(self.labels)
        return {LABEL_NAMES[i]: counts.get(i, 0) for i in range(len(LABEL_NAMES))}


# ══════════════════════════════════════════════════════════════════════
#  DYNAMIC PADDING COLLATOR
# ══════════════════════════════════════════════════════════════════════
@dataclass
class DynamicPaddingCollator:
    """
    Pads each batch to the length of the LONGEST sequence in that batch.

    Why this matters:
    - Static padding (to max_len=128) wastes compute on short sequences
    - Dynamic padding adapts per-batch → ~20% faster training
    - Especially helpful for Arabic where sentence lengths vary widely
    """
    tokenizer: PreTrainedTokenizerBase
    padding:   str = "longest"

    def __call__(self, features: list[dict]) -> dict:
        input_ids      = [f["input_ids"]      for f in features]
        attention_masks= [f["attention_mask"] for f in features]
        labels         = [f["label"]          for f in features]

        # Pad to longest in batch
        max_len = max(len(ids) for ids in input_ids)
        pad_id  = self.tokenizer.pad_token_id or 0

        padded_ids   = []
        padded_masks = []
        for ids, mask in zip(input_ids, attention_masks):
            pad_len = max_len - len(ids)
            padded_ids.append(  ids  + [pad_id] * pad_len)
            padded_masks.append(mask + [0]      * pad_len)

        return {
            "input_ids":      torch.tensor(padded_ids,    dtype=torch.long),
            "attention_mask": torch.tensor(padded_masks,  dtype=torch.long),
            "labels":         torch.tensor(labels,        dtype=torch.long),
        }


# ══════════════════════════════════════════════════════════════════════
#  DATALOADER FACTORY
# ══════════════════════════════════════════════════════════════════════
def build_dataloaders(
    train_path:    str,
    val_path:      str,
    test_path:     str,
    tokenizer:     PreTrainedTokenizerBase,
    cfg,                                   # TrainingConfig
) -> tuple[DataLoader, DataLoader, DataLoader]:
    """
    Builds train/val/test DataLoaders with all optimizations:
    - Dynamic padding
    - Shuffle train only
    - pin_memory for GPU speed
    - num_workers for parallel loading
    """
    train_df = pd.read_csv(train_path)
    val_df   = pd.read_csv(val_path)
    test_df  = pd.read_csv(test_path)

    logger.info(f"Train: {len(train_df)} | Val: {len(val_df)} | Test: {len(test_df)}")

    train_ds = EmotionDataset(train_df, tokenizer, cfg.max_len)
    val_ds   = EmotionDataset(val_df,   tokenizer, cfg.max_len)
    test_ds  = EmotionDataset(test_df,  tokenizer, cfg.max_len)

    collator = DynamicPaddingCollator(tokenizer)

    # Log class distribution
    dist = train_ds.get_label_distribution()
    logger.info("Train label distribution:")
    for lbl, cnt in dist.items():
        logger.info(f"  {lbl:<12}: {cnt}")

    pin_memory = torch.cuda.is_available()

    train_loader = DataLoader(
        train_ds,
        batch_size  = cfg.train_batch_size,
        shuffle     = True,
        collate_fn  = collator,
        num_workers = cfg.dataloader_workers,
        pin_memory  = pin_memory,
        drop_last   = False,
    )
    val_loader = DataLoader(
        val_ds,
        batch_size  = cfg.eval_batch_size,
        shuffle     = False,
        collate_fn  = collator,
        num_workers = cfg.dataloader_workers,
        pin_memory  = pin_memory,
    )
    test_loader = DataLoader(
        test_ds,
        batch_size  = cfg.eval_batch_size,
        shuffle     = False,
        collate_fn  = collator,
        num_workers = cfg.dataloader_workers,
        pin_memory  = pin_memory,
    )

    return train_loader, val_loader, test_loader


# ══════════════════════════════════════════════════════════════════════
#  CLASS WEIGHTS CALCULATOR
# ══════════════════════════════════════════════════════════════════════
def compute_class_weights(
    train_path: str,
    label_col:  str = "label",
    crisis_weight_mul: float = 3.0,
    device: torch.device = None,
) -> torch.Tensor:
    """
    Compute inverse-frequency class weights.
    Applies extra weight multiplier to crisis class for safety.
    """
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from config import LABELS, NUM_CLASSES
    from sklearn.utils.class_weight import compute_class_weight

    df     = pd.read_csv(train_path)
    labels = [LABELS[l] for l in df[label_col] if l in LABELS]

    weights = compute_class_weight(
        'balanced',
        classes = np.arange(NUM_CLASSES),
        y       = labels,
    )

    # Boost crisis class weight
    crisis_idx = LABELS.get("crisis", 7)
    weights[crisis_idx] *= crisis_weight_mul

    logger.info(f"Class weights: { {list(LABELS.keys())[i]: round(w,3) for i, w in enumerate(weights)} }")

    tensor = torch.tensor(weights, dtype=torch.float32)
    if device:
        tensor = tensor.to(device)
    return tensor
