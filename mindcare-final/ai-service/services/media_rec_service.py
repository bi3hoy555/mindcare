# services/media_rec_service.py
"""
Media Recommendation Service — Task 1 Integration
Mood-based book and movie recommendations using TF-IDF + cosine similarity.
"""
import warnings
import logging
import numpy as np
import pandas as pd
from pathlib import Path
from functools import lru_cache
from typing import List, Dict, Any

warnings.filterwarnings("ignore")
logger = logging.getLogger(__name__)

DATASET_DIR = Path(__file__).parent.parent / "dataset"
MOVIES_CSV  = DATASET_DIR / "movies.csv"
BOOKS_CSV   = DATASET_DIR / "books.csv"

# Mood → descriptive keywords for TF-IDF query
MOOD_DESCRIPTORS: Dict[str, str] = {
    "happy":     "joyful cheerful excited content delighted fun playful uplifting light happy comedy romance",
    "sad":       "melancholic sorrow grief loss heartbroken lonely drama emotional tearful redemption",
    "anxious":   "nervous worried tense uncertain fearful thriller suspense mystery psychological",
    "stressed":  "overwhelmed pressure burden exhausted burnout drama healing recovery mindfulness",
    "depressed": "hopeless empty meaningless dark isolated numb drama introspective healing rebuilding",
    "angry":     "frustrated betrayed bitter resentful justice action revenge confrontational intense",
    "neutral":   "calm balanced reflective contemplative peaceful documentary informative educational",
    "crisis":    "healing recovery hope support gentle caring nurturing uplifting hopeful inspiring",
}


@lru_cache(maxsize=1)
def _load_data():
    """Load and cache books and movies dataframes once."""
    movies_df = pd.DataFrame()
    books_df  = pd.DataFrame()

    if MOVIES_CSV.exists():
        movies_df = pd.read_csv(MOVIES_CSV, low_memory=False)
        logger.info(f"✅ Movies loaded: {len(movies_df):,} rows")
    else:
        logger.warning(f"⚠️  Movies CSV not found: {MOVIES_CSV}")

    if BOOKS_CSV.exists():
        books_df = pd.read_csv(BOOKS_CSV, low_memory=False)
        logger.info(f"✅ Books loaded:  {len(books_df):,} rows")
    else:
        logger.warning(f"⚠️  Books CSV not found: {BOOKS_CSV}")

    return movies_df, books_df


def _make_feature_text(row: pd.Series) -> str:
    """Combine relevant columns into one searchable text blob."""
    parts = []
    for col in ("overview", "genres", "mood", "tone", "themes", "title"):
        val = row.get(col)
        if val is not None and pd.notna(val):
            parts.append(str(val))
    return " ".join(parts).lower()


def _recommend(df: pd.DataFrame, mood: str, limit: int, media_type: str) -> List[Dict]:
    """Return top `limit` items from `df` scored against `mood` descriptor."""
    if df.empty:
        return []

    df = df.copy().reset_index(drop=True)
    df["_feat"] = df.apply(_make_feature_text, axis=1)

    mood_query = MOOD_DESCRIPTORS.get(mood, mood)

    # ── Try mood column filter first ──────────────────────────────
    filtered = df
    if "mood" in df.columns:
        mask = df["mood"].fillna("").str.lower().str.contains(mood, na=False)
        if mask.sum() >= max(limit, 5):
            filtered = df[mask].copy()

    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        all_texts = list(filtered["_feat"]) + [mood_query]
        vec       = TfidfVectorizer(max_features=3000, ngram_range=(1, 2))
        mat       = vec.fit_transform(all_texts)
        sims      = cosine_similarity(mat[-1], mat[:-1]).flatten()

        filtered = filtered.copy()
        filtered["_score"] = sims

        if "rating" in filtered.columns:
            r_col = pd.to_numeric(filtered["rating"], errors="coerce").fillna(6.0)
            max_r = r_col.max() or 10
            filtered["_score"] += (r_col / max_r) * 0.25   # blend TF-IDF with rating

        top = filtered.nlargest(limit, "_score")
    except Exception as e:
        logger.warning(f"TF-IDF failed ({e}), falling back to top-rated")
        if "rating" in filtered.columns:
            top = (
                filtered
                .assign(_rating=pd.to_numeric(filtered["rating"], errors="coerce").fillna(0))
                .nlargest(limit, "_rating")
            )
        else:
            top = filtered.head(limit)

    results = []
    for idx, (_, row) in enumerate(top.iterrows()):
        results.append({
            "id":       idx,
            "type":     media_type,
            "title":    str(row.get("title", "Unknown")),
            "overview": str(row.get("overview", ""))[:280] if pd.notna(row.get("overview")) else "",
            "genres":   str(row.get("genres",   ""))        if pd.notna(row.get("genres"))   else "",
            "mood":     str(row.get("mood",     ""))        if pd.notna(row.get("mood"))     else "",
            "rating":   float(row.get("rating", 7.0))       if pd.notna(row.get("rating"))   else 7.0,
            "year":     int(row.get("year", 0))             if pd.notna(row.get("year"))     else 0,
        })
    return results


def get_media_recommendations(mood: str, limit: int = 6) -> Dict[str, Any]:
    """Entry point: return books + movies for the given mood."""
    movies_df, books_df = _load_data()
    return {
        "mood":   mood,
        "movies": _recommend(movies_df, mood, limit, "movie"),
        "books":  _recommend(books_df,  mood, limit, "book"),
    }
