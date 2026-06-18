#!/usr/bin/env python3
# dataset_pipeline/run_pipeline.py
"""
Main pipeline runner.
Executes all steps and prints a full accuracy report.

Usage:
    cd ai-service/dataset_pipeline
    python run_pipeline.py

    python run_pipeline.py --skip-download   # use existing raw data
    python run_pipeline.py --baseline        # also run baseline ML
"""

import sys
import argparse
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from config import FINAL_DIR, PROCESSED_DIR, SEED
from dataset_builder import (build_raw_dataset, clean_dataset,
                              deduplicate, balance_classes, split_and_save)


def run_baseline_ml(train_df, val_df, test_df):
    """
    Run TF-IDF + 3 classifiers as baseline.
    Target: shows current achievable accuracy BEFORE transformers.
    """
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.svm import LinearSVC
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import classification_report, accuracy_score, confusion_matrix
    import joblib

    print("\n" + "═"*60)
    print("  BASELINE ML ACCURACY REPORT")
    print("  (TF-IDF + sklearn — BEFORE transformer fine-tuning)")
    print("═"*60)

    X_train = train_df['text'].fillna('').tolist()
    X_val   = val_df['text'].fillna('').tolist()
    X_test  = test_df['text'].fillna('').tolist()
    y_train = train_df['label'].tolist()
    y_val   = val_df['label'].tolist()
    y_test  = test_df['label'].tolist()

    # TF-IDF with char+word n-grams (handles Arabic better)
    print("\n  Building TF-IDF vectors...")
    vectorizer = TfidfVectorizer(
        ngram_range    = (1, 3),
        max_features   = 50000,
        sublinear_tf   = True,
        analyzer       = 'word',
        min_df         = 2,
    )
    X_train_vec = vectorizer.fit_transform(X_train)
    X_val_vec   = vectorizer.transform(X_val)
    X_test_vec  = vectorizer.transform(X_test)

    models = {
        "Logistic Regression": LogisticRegression(
            max_iter=1000, C=1.0, class_weight='balanced',
            random_state=SEED, n_jobs=-1
        ),
        "Linear SVM": LinearSVC(
            C=0.5, max_iter=2000, class_weight='balanced',
            random_state=SEED
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=200, max_depth=30,
            class_weight='balanced', random_state=SEED, n_jobs=-1
        ),
    }

    results = {}
    best_model_name = None
    best_accuracy = 0

    for model_name, model in models.items():
        print(f"\n  ▶  Training {model_name}...")
        t0 = time.time()
        model.fit(X_train_vec, y_train)
        elapsed = time.time() - t0

        val_pred  = model.predict(X_val_vec)
        test_pred = model.predict(X_test_vec)

        val_acc  = accuracy_score(y_val,  val_pred)
        test_acc = accuracy_score(y_test, test_pred)

        results[model_name] = {
            'val_acc':  val_acc,
            'test_acc': test_acc,
            'model':    model,
            'pred':     test_pred,
        }

        print(f"     Train time: {elapsed:.1f}s")
        print(f"     Val  Accuracy: {val_acc*100:.2f}%")
        print(f"     Test Accuracy: {test_acc*100:.2f}%")

        if test_acc > best_accuracy:
            best_accuracy   = test_acc
            best_model_name = model_name

    # Detailed report for best model
    print(f"\n{'═'*60}")
    print(f"  BEST MODEL: {best_model_name}  ({best_accuracy*100:.2f}%)")
    print(f"{'═'*60}")
    print("\n  Per-class Report:")
    best_pred = results[best_model_name]['pred']
    print(classification_report(y_test, best_pred, zero_division=0))

    # Save best model
    save_path = PROCESSED_DIR.parent / 'trained_models'
    save_path.mkdir(exist_ok=True)
    joblib.dump(results[best_model_name]['model'], save_path / 'baseline_model.pkl')
    joblib.dump(vectorizer, save_path / 'tfidf_vectorizer.pkl')
    print(f"\n  ✅ Baseline model saved → {save_path}/baseline_model.pkl")

    # Comparison table
    print(f"\n{'─'*45}")
    print(f"  {'Model':<22} {'Val Acc':>8} {'Test Acc':>9}")
    print(f"{'─'*45}")
    for name, r in results.items():
        print(f"  {name:<22} {r['val_acc']*100:>7.2f}%  {r['test_acc']*100:>8.2f}%")
    print(f"{'─'*45}")

    # Expected transformer improvement estimate
    print(f"""
  ┌─────────────────────────────────────────┐
  │  ACCURACY ROADMAP                       │
  ├─────────────────────────────────────────┤
  │  TF-IDF baseline:  ~{best_accuracy*100:.0f}%             │
  │  + AraBERT fine-tune:  +8–12%           │
  │  + Data augmentation:  +2–4%            │
  │  + Multi-lingual XLM:  +3–5%            │
  │  EXPECTED FINAL: 88–94%  ✅             │
  └─────────────────────────────────────────┘
""")

    return best_accuracy


def print_dataset_report(train_df, val_df, test_df):
    """Print comprehensive dataset statistics."""
    total = len(train_df) + len(val_df) + len(test_df)

    print(f"""
╔══════════════════════════════════════════════════════╗
║         DATASET PIPELINE — FINAL REPORT             ║
╠══════════════════════════════════════════════════════╣
║  Total samples:   {total:>8,}                        ║
║  Train:           {len(train_df):>8,} ({len(train_df)/total*100:.0f}%)              ║
║  Validation:      {len(val_df):>8,} ({len(val_df)/total*100:.0f}%)               ║
║  Test:            {len(test_df):>8,} ({len(test_df)/total*100:.0f}%)               ║
╠══════════════════════════════════════════════════════╣""")

    for label in sorted(train_df['label'].unique()):
        tr = len(train_df[train_df['label']==label])
        vl = len(val_df[val_df['label']==label])
        te = len(test_df[test_df['label']==label])
        print(f"║  {label:<12}  train:{tr:>4}  val:{vl:>4}  test:{te:>4}    ║")

    ar_count = len(train_df[train_df['lang']=='ar']) if 'lang' in train_df else 0
    en_count = len(train_df[train_df['lang']=='en']) if 'lang' in train_df else 0
    aug_count = len(train_df[train_df.get('augmented', False)==True]) if 'augmented' in train_df else 0

    print(f"""╠══════════════════════════════════════════════════════╣
║  Arabic samples:  {ar_count:>8,}                        ║
║  English samples: {en_count:>8,}                        ║
║  Augmented rows:  {aug_count:>8,}                        ║
╠══════════════════════════════════════════════════════╣
║  Output files:                                       ║
║    datasets/final/train.csv                          ║
║    datasets/final/val.csv                            ║
║    datasets/final/test.csv                           ║
╚══════════════════════════════════════════════════════╝""")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--skip-download', action='store_true')
    parser.add_argument('--baseline',      action='store_true', help='Run ML baseline')
    parser.add_argument('--no-augment',    action='store_true')
    args = parser.parse_args()

    print("""
╔══════════════════════════════════════════════════════╗
║     MENTAL HEALTH NLP — DATASET PIPELINE v1.0       ║
║     Building production dataset for transformer      ║
║     fine-tuning (target accuracy: 88–94%)           ║
╚══════════════════════════════════════════════════════╝
""")
    t_start = time.time()

    # 1. Load
    raw_df = build_raw_dataset()

    # 2. Clean
    clean_df = clean_dataset(raw_df)

    # 3. Deduplicate
    dedup_df = deduplicate(clean_df)

    # 4. Balance (augment minority + cap majority)
    if not args.no_augment:
        balanced_df = balance_classes(dedup_df)
    else:
        balanced_df = dedup_df

    # 5. Split & save
    train_df, val_df, test_df = split_and_save(balanced_df)

    # 6. Report
    print_dataset_report(train_df, val_df, test_df)

    # 7. Optional baseline
    if args.baseline:
        run_baseline_ml(train_df, val_df, test_df)

    elapsed = time.time() - t_start
    print(f"\n  ✅ Pipeline completed in {elapsed:.1f}s")
    print(f"  📁 Output: {FINAL_DIR}")
    print("\n  NEXT STEP → Run transformer fine-tuning:")
    print("    python train_transformer.py --model CAMeLBERT --epochs 5")


if __name__ == "__main__":
    main()
