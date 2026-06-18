# transformer_training/metrics.py
"""
Professional metrics computation.
Special focus on crisis, depressed, anxious classes.
Generates: classification_report.txt, confusion_matrix.png, metrics.json
"""

import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from sklearn.metrics import (
    accuracy_score, f1_score, precision_score, recall_score,
    classification_report, confusion_matrix,
    roc_auc_score, average_precision_score,
)
from sklearn.preprocessing import label_binarize

# Import lazily to avoid circular imports
def _get_config():
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from config import LABEL_NAMES, NUM_CLASSES, CRITICAL_CLASSES
    return LABEL_NAMES, NUM_CLASSES, CRITICAL_CLASSES


# ══════════════════════════════════════════════════════════════════════
#  CORE METRICS
# ══════════════════════════════════════════════════════════════════════
def compute_all_metrics(
    y_true:  list[int],
    y_pred:  list[int],
    y_probs: np.ndarray | None = None,   # shape [N, num_classes]
    crisis_threshold: float = 0.35,
) -> dict:
    """
    Compute all metrics for the full evaluation pipeline.

    Args:
        y_true:           ground-truth label indices
        y_pred:           predicted label indices
        y_probs:          softmax probabilities [N, num_classes]
        crisis_threshold: custom threshold for crisis class (lower = more sensitive)

    Returns:
        dict with all metrics
    """
    LABEL_NAMES, NUM_CLASSES, CRITICAL_CLASSES = _get_config()

    y_true = np.array(y_true)
    y_pred = np.array(y_pred)

    from config import LABELS
    crisis_idx    = LABELS.get("crisis", 7)
    depressed_idx = LABELS.get("depressed", 4)
    anxious_idx   = LABELS.get("anxious", 2)

    # ── Apply custom crisis threshold ─────────────────────────────────
    if y_probs is not None:
        y_pred_adjusted = y_pred.copy()
        crisis_probs    = y_probs[:, crisis_idx]
        # Override prediction where crisis prob > threshold
        crisis_mask = crisis_probs >= crisis_threshold
        y_pred_adjusted[crisis_mask] = crisis_idx
    else:
        y_pred_adjusted = y_pred

    # ── Global metrics ────────────────────────────────────────────────
    metrics = {
        "accuracy":     round(float(accuracy_score(y_true, y_pred_adjusted)), 4),
        "f1_macro":     round(float(f1_score(y_true, y_pred_adjusted, average='macro',    zero_division=0)), 4),
        "f1_weighted":  round(float(f1_score(y_true, y_pred_adjusted, average='weighted', zero_division=0)), 4),
        "precision_macro":   round(float(precision_score(y_true, y_pred_adjusted, average='macro',    zero_division=0)), 4),
        "recall_macro":      round(float(recall_score(   y_true, y_pred_adjusted, average='macro',    zero_division=0)), 4),
    }

    # ── Per-class metrics ─────────────────────────────────────────────
    per_class = {}
    labels_range = list(range(NUM_CLASSES))

    p_scores = precision_score(y_true, y_pred_adjusted, labels=labels_range, average=None, zero_division=0)
    r_scores = recall_score(   y_true, y_pred_adjusted, labels=labels_range, average=None, zero_division=0)
    f_scores = f1_score(       y_true, y_pred_adjusted, labels=labels_range, average=None, zero_division=0)

    for i, name in enumerate(LABEL_NAMES):
        per_class[name] = {
            "precision": round(float(p_scores[i]), 4),
            "recall":    round(float(r_scores[i]), 4),
            "f1":        round(float(f_scores[i]), 4),
            "support":   int(np.sum(y_true == i)),
        }
    metrics["per_class"] = per_class

    # ── Critical class deep analysis ─────────────────────────────────
    critical = {}
    for cls_name, cls_idx in [("crisis",    crisis_idx),
                               ("depressed", depressed_idx),
                               ("anxious",   anxious_idx)]:
        tp = int(np.sum((y_true == cls_idx) & (y_pred_adjusted == cls_idx)))
        fp = int(np.sum((y_true != cls_idx) & (y_pred_adjusted == cls_idx)))
        fn = int(np.sum((y_true == cls_idx) & (y_pred_adjusted != cls_idx)))
        tn = int(np.sum((y_true != cls_idx) & (y_pred_adjusted != cls_idx)))

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall    = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1        = 2*precision*recall / (precision+recall) if (precision+recall) > 0 else 0.0

        critical[cls_name] = {
            "precision":    round(precision, 4),
            "recall":       round(recall, 4),
            "f1":           round(f1, 4),
            "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "missed_cases": fn,   # CRITICAL: how many crisis cases we MISSED
        }

        # Warning if crisis recall is low
        if cls_name == "crisis" and recall < 0.80:
            print(f"\n  ⚠️  WARNING: Crisis recall = {recall:.2%} — {fn} cases MISSED!")
            print(f"     Consider lowering crisis_threshold (current: {crisis_threshold})")

    metrics["critical_analysis"] = critical

    # ── ROC-AUC (if probabilities available) ─────────────────────────
    if y_probs is not None:
        try:
            y_bin  = label_binarize(y_true, classes=list(range(NUM_CLASSES)))
            roc_auc = roc_auc_score(y_bin, y_probs, average='macro', multi_class='ovr')
            metrics["roc_auc_macro"] = round(float(roc_auc), 4)
        except Exception:
            metrics["roc_auc_macro"] = None

    metrics["crisis_threshold_used"] = crisis_threshold
    return metrics


# ══════════════════════════════════════════════════════════════════════
#  CONFUSION MATRIX PLOT
# ══════════════════════════════════════════════════════════════════════
def plot_confusion_matrix(
    y_true: list[int],
    y_pred: list[int],
    save_path: str,
    title: str = "Confusion Matrix",
    normalize: bool = True,
):
    LABEL_NAMES, NUM_CLASSES, _ = _get_config()

    cm = confusion_matrix(y_true, y_pred, labels=list(range(NUM_CLASSES)))

    fig, axes = plt.subplots(1, 2, figsize=(22, 8))

    # Raw counts
    sns.heatmap(cm, annot=True, fmt='d', cmap='Purples', ax=axes[0],
                xticklabels=LABEL_NAMES, yticklabels=LABEL_NAMES,
                linewidths=0.5, linecolor='white')
    axes[0].set_title(f"{title} — Raw Counts", fontsize=13, fontweight='bold', pad=12)
    axes[0].set_ylabel("True Label", fontsize=11)
    axes[0].set_xlabel("Predicted Label", fontsize=11)
    axes[0].tick_params(axis='x', rotation=45)

    # Normalized (row-wise)
    cm_norm = cm.astype(float) / cm.sum(axis=1, keepdims=True).clip(min=1)
    sns.heatmap(cm_norm, annot=True, fmt='.2f', cmap='RdYlGn',
                ax=axes[1], vmin=0, vmax=1,
                xticklabels=LABEL_NAMES, yticklabels=LABEL_NAMES,
                linewidths=0.5, linecolor='white')
    axes[1].set_title(f"{title} — Normalized", fontsize=13, fontweight='bold', pad=12)
    axes[1].set_ylabel("True Label", fontsize=11)
    axes[1].set_xlabel("Predicted Label", fontsize=11)
    axes[1].tick_params(axis='x', rotation=45)

    # Highlight diagonal
    for ax in axes:
        for i in range(NUM_CLASSES):
            ax.add_patch(plt.Rectangle((i, i), 1, 1, fill=False, edgecolor='navy', lw=2))

    plt.suptitle(title, fontsize=15, fontweight='bold', y=1.02)
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  📊 Confusion matrix saved → {save_path}")


# ══════════════════════════════════════════════════════════════════════
#  FULL REPORT GENERATOR
# ══════════════════════════════════════════════════════════════════════
def generate_full_report(
    y_true:    list[int],
    y_pred:    list[int],
    y_probs:   np.ndarray | None,
    report_dir: str,
    experiment_name: str = "eval",
    crisis_threshold: float = 0.35,
):
    """Generate all report files."""
    LABEL_NAMES, NUM_CLASSES, _ = _get_config()
    report_dir = Path(report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)

    # 1. Compute metrics
    print("  📊 Computing metrics...")
    metrics = compute_all_metrics(y_true, y_pred, y_probs, crisis_threshold)

    # 2. Save metrics.json
    metrics_path = report_dir / f"{experiment_name}_metrics.json"
    with open(metrics_path, 'w', encoding='utf-8') as f:
        json.dump(metrics, f, indent=2, ensure_ascii=False)
    print(f"  ✅ metrics.json → {metrics_path}")

    # 3. classification_report.txt
    id2label     = {i: n for i, n in enumerate(LABEL_NAMES)}
    report_str   = classification_report(
        y_true, y_pred,
        target_names = LABEL_NAMES,
        zero_division = 0,
    )
    report_path  = report_dir / f"{experiment_name}_classification_report.txt"
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(f"Experiment: {experiment_name}\n")
        f.write(f"Crisis threshold: {crisis_threshold}\n")
        f.write("="*60 + "\n")
        f.write(report_str)
        f.write("\n\n── Critical Class Analysis ──\n")
        for cls, vals in metrics.get("critical_analysis", {}).items():
            f.write(f"\n{cls.upper()}\n")
            for k, v in vals.items():
                f.write(f"  {k:<20}: {v}\n")
    print(f"  ✅ classification_report.txt → {report_path}")

    # 4. Confusion matrix
    cm_path = report_dir / f"{experiment_name}_confusion_matrix.png"
    plot_confusion_matrix(y_true, y_pred, str(cm_path),
                          title=f"Confusion Matrix — {experiment_name}")

    # 5. Print summary to console
    print(f"""
╔══════════════════════════════════════════════════════════╗
║   EVALUATION RESULTS — {experiment_name:<32}║
╠══════════════════════════════════════════════════════════╣
║   Accuracy:      {metrics['accuracy']*100:>6.2f}%                              ║
║   Macro F1:      {metrics['f1_macro']*100:>6.2f}%                              ║
║   Weighted F1:   {metrics['f1_weighted']*100:>6.2f}%                              ║
║   ROC-AUC:       {str(round(metrics.get('roc_auc_macro',0)*100,2) if metrics.get('roc_auc_macro') else 'N/A'):>6}%                              ║
╠══════════════════════════════════════════════════════════╣""")

    for cls, vals in metrics.get("per_class", {}).items():
        flag = " ⚠️" if cls in ("crisis","depressed") and vals["recall"] < 0.80 else ""
        print(f"║   {cls:<12}  P:{vals['precision']:.2f}  R:{vals['recall']:.2f}  F1:{vals['f1']:.2f}  n={vals['support']:<5}{flag:<3}║")

    print(f"""╠══════════════════════════════════════════════════════════╣
║   Crisis missed cases: {metrics['critical_analysis']['crisis']['missed_cases']:<33}║
╚══════════════════════════════════════════════════════════╝""")

    return metrics
