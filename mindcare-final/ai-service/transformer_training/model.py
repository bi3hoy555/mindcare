# transformer_training/model.py
"""
EmotionClassifier — transformer backbone + classification head.

Anti-overfitting design:
  - Dropout on hidden states + attention + classifier head
  - Label smoothing in loss function
  - Weighted cross-entropy for class imbalance
  - Optional gradient checkpointing to trade compute for memory
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from transformers import AutoModel, AutoConfig
import logging

logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════════
#  LABEL SMOOTHING LOSS
# ══════════════════════════════════════════════════════════════════════
class LabelSmoothingCrossEntropy(nn.Module):
    """
    Cross-entropy with label smoothing.

    Why this prevents overfitting:
    - Standard CE: target = [0,0,0,1,0,0,0,0]
    - Smoothed CE:  target = [0.01,0.01,0.01,0.93,0.01,0.01,0.01,0.01]
    - Model learns "I'm 93% sure, not 100%" → better calibration
    - Prevents the model from becoming overconfident on training data
    - Particularly helpful when dataset has some label noise

    Args:
        smoothing:   smoothing factor (0.1 = 10% of mass spread to other classes)
        weight:      per-class weights tensor (for class imbalance)
    """

    def __init__(self, smoothing: float = 0.1,
                 weight: torch.Tensor | None = None,
                 ignore_index: int = -100):
        super().__init__()
        self.smoothing    = smoothing
        self.weight       = weight
        self.ignore_index = ignore_index

    def forward(self, logits: torch.Tensor,
                targets: torch.Tensor) -> torch.Tensor:
        n_classes = logits.size(-1)

        # Compute log probabilities
        log_probs = F.log_softmax(logits, dim=-1)

        # Smooth target distribution
        with torch.no_grad():
            smooth_dist = torch.full_like(log_probs, self.smoothing / (n_classes - 1))
            smooth_dist.scatter_(-1, targets.unsqueeze(-1), 1.0 - self.smoothing)

        # Weighted NLL loss
        if self.weight is not None:
            w = self.weight[targets].unsqueeze(-1)
            loss = -(smooth_dist * log_probs * w).sum(-1)
        else:
            loss = -(smooth_dist * log_probs).sum(-1)

        return loss.mean()


# ══════════════════════════════════════════════════════════════════════
#  EMOTION CLASSIFIER
# ══════════════════════════════════════════════════════════════════════
class EmotionClassifier(nn.Module):
    """
    Transformer backbone + 2-layer classification head.

    Architecture:
      [CLS] token → LayerNorm → Dropout → Linear(hidden→256)
             → GELU → Dropout → Linear(256→n_classes)

    The 2-layer head learns task-specific features on top of
    general transformer representations.
    """

    def __init__(
        self,
        model_name:        str,
        num_classes:       int,
        hidden_dropout:    float = 0.1,
        attention_dropout: float = 0.1,
        classifier_dropout:float = 0.2,
        label_smoothing:   float = 0.1,
        class_weights:     torch.Tensor | None = None,
        gradient_checkpointing: bool = False,
    ):
        super().__init__()
        self.num_classes = num_classes

        # ── Load pre-trained transformer ────────────────────────────
        config = AutoConfig.from_pretrained(
            model_name,
            num_labels          = num_classes,
            hidden_dropout_prob  = hidden_dropout,
            attention_probs_dropout_prob = attention_dropout,
        )
        self.backbone = AutoModel.from_pretrained(model_name, config=config)

        if gradient_checkpointing:
            self.backbone.gradient_checkpointing_enable()
            logger.info("  ✅ Gradient checkpointing enabled (saves ~30% VRAM)")

        hidden_size = config.hidden_size  # 768 for BERT-base

        # ── Classification head ─────────────────────────────────────
        self.classifier = nn.Sequential(
            nn.LayerNorm(hidden_size),
            nn.Dropout(classifier_dropout),
            nn.Linear(hidden_size, 256),
            nn.GELU(),
            nn.Dropout(classifier_dropout / 2),
            nn.Linear(256, num_classes),
        )

        # Initialize head weights (better than default uniform)
        self._init_weights()

        # ── Loss function ────────────────────────────────────────────
        self.criterion = LabelSmoothingCrossEntropy(
            smoothing = label_smoothing,
            weight    = class_weights,
        )

        total, trainable = self._count_params()
        logger.info(f"  Model: {model_name}")
        logger.info(f"  Parameters: {total/1e6:.1f}M total, {trainable/1e6:.1f}M trainable")

    def _init_weights(self):
        for module in self.classifier.modules():
            if isinstance(module, nn.Linear):
                nn.init.xavier_uniform_(module.weight)
                if module.bias is not None:
                    nn.init.zeros_(module.bias)

    def _count_params(self) -> tuple[int, int]:
        total     = sum(p.numel() for p in self.parameters())
        trainable = sum(p.numel() for p in self.parameters() if p.requires_grad)
        return total, trainable

    def forward(
        self,
        input_ids:      torch.Tensor,
        attention_mask: torch.Tensor,
        labels:         torch.Tensor | None = None,
    ) -> dict:
        """
        Forward pass.

        Returns:
            dict with 'loss' (if labels given), 'logits', 'probabilities'
        """
        outputs = self.backbone(
            input_ids      = input_ids,
            attention_mask = attention_mask,
        )

        # Use [CLS] token representation
        cls_output = outputs.last_hidden_state[:, 0, :]   # [B, hidden]

        logits = self.classifier(cls_output)               # [B, num_classes]
        probs  = F.softmax(logits, dim=-1)                 # [B, num_classes]

        result = {"logits": logits, "probabilities": probs}

        if labels is not None:
            result["loss"] = self.criterion(logits, labels)

        return result

    def predict(self, input_ids, attention_mask) -> torch.Tensor:
        """Returns class indices."""
        with torch.no_grad():
            out = self.forward(input_ids, attention_mask)
        return torch.argmax(out["logits"], dim=-1)

    def freeze_backbone(self, num_layers_to_freeze: int = 6):
        """
        Freeze bottom N transformer layers.
        Useful when fine-tuning with small dataset to prevent catastrophic forgetting.
        Top layers (closer to output) remain trainable.
        """
        encoder = getattr(self.backbone, 'encoder', None) or \
                  getattr(self.backbone, 'roberta', None)

        if encoder is None:
            logger.warning("Cannot find encoder to freeze")
            return

        layers = getattr(encoder, 'layer', None) or \
                 getattr(encoder, 'encoder', {}).get('layer', [])

        for i, layer in enumerate(layers):
            if i < num_layers_to_freeze:
                for param in layer.parameters():
                    param.requires_grad = False

        frozen = sum(1 for p in self.parameters() if not p.requires_grad)
        logger.info(f"  ❄️  Froze first {num_layers_to_freeze} layers "
                    f"({frozen/1e6:.1f}M params frozen)")

    def unfreeze_all(self):
        for param in self.parameters():
            param.requires_grad = True
        logger.info("  🔥 All layers unfrozen")


# ══════════════════════════════════════════════════════════════════════
#  MODEL FACTORY
# ══════════════════════════════════════════════════════════════════════
def build_model(cfg, class_weights: torch.Tensor | None = None) -> EmotionClassifier:
    """Build EmotionClassifier from TrainingConfig."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from config import NUM_CLASSES

    model = EmotionClassifier(
        model_name          = cfg.model_name,
        num_classes         = NUM_CLASSES,
        hidden_dropout      = cfg.hidden_dropout,
        attention_dropout   = cfg.attention_dropout,
        classifier_dropout  = cfg.classifier_dropout,
        label_smoothing     = cfg.label_smoothing,
        class_weights       = class_weights,
        gradient_checkpointing = cfg.gradient_checkpointing,
    )

    return model
