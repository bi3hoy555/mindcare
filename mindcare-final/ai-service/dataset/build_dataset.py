"""
MindCare Dataset Builder v2
Sources accessible via GitHub:
  1. MovieTweetings (38k movies + genres) 
  2. Goodbooks-10k (10k books + tags)
"""
import io, requests, pandas as pd, re
from pathlib import Path

# ── Genre → Mood mapping ──────────────────────────────────
MOVIE_GENRE_MOODS = {
    "Animation":   ["sad","depressed","stressed"],
    "Comedy":      ["sad","depressed","angry"],
    "Family":      ["sad","depressed","neutral"],
    "Adventure":   ["stressed","anxious","neutral"],
    "Action":      ["stressed","angry","neutral"],
    "Drama":       ["neutral","sad","depressed"],
    "Romance":     ["happy","neutral","sad"],
    "Documentary": ["anxious","neutral","stressed"],
    "Musical":     ["sad","happy","depressed"],
    "Music":       ["sad","happy","anxious"],
    "Fantasy":     ["depressed","sad","neutral"],
    "Sci-Fi":      ["neutral","stressed","anxious"],
    "Mystery":     ["neutral","anxious"],
    "Crime":       ["neutral","angry"],
    "History":     ["neutral","depressed"],
    "Biography":   ["depressed","neutral","stressed"],
    "Short":       ["neutral"],
    "Sport":       ["stressed","happy","neutral"],
    "War":         ["neutral","depressed"],
}

BOOK_GENRE_MOODS = {
    "self-help":        ["anxious","stressed","depressed"],
    "psychology":       ["depressed","anxious","sad"],
    "mental-health":    ["depressed","anxious","sad","stressed"],
    "philosophy":       ["neutral","depressed","anxious"],
    "humor":            ["sad","depressed","angry"],
    "comics":           ["sad","depressed"],
    "fiction":          ["neutral","sad","depressed"],
    "fantasy":          ["depressed","sad","neutral"],
    "science-fiction":  ["neutral","stressed"],
    "adventure":        ["stressed","anxious","neutral"],
    "mystery":          ["neutral","anxious"],
    "biography":        ["depressed","stressed","neutral"],
    "history":          ["neutral","depressed"],
    "religion":         ["depressed","anxious","sad"],
    "spirituality":     ["depressed","anxious","sad"],
    "poetry":           ["sad","happy","depressed"],
    "classics":         ["neutral","sad","depressed"],
    "romance":          ["happy","sad","neutral"],
    "children":         ["sad","depressed"],
    "young-adult":      ["sad","neutral","depressed"],
    "business":         ["stressed","neutral"],
    "science":          ["neutral","anxious"],
    "nonfiction":       ["neutral","depressed","anxious"],
    "memoir":           ["depressed","neutral","stressed"],
    "inspirational":    ["depressed","sad","anxious"],
    "motivational":     ["depressed","stressed","anxious"],
}

REASON_AR = {
    "happy":    "يعزز مشاعر السعادة ويضاعفها",
    "sad":      "يساعدك على تجاوز الحزن والتعافي",
    "anxious":  "يهدئ القلق ويصرف الذهن بشكل إيجابي",
    "stressed": "يساعد على تفريغ التوتر والاسترخاء",
    "depressed":"يبث الأمل ويساعد على الخروج من الاكتئاب",
    "angry":    "يساعد على التهدئة وإدارة الغضب",
    "neutral":  "محتوى ممتع ومفيد لحالتك",
    "crisis":   "محتوى داعم ومُلهِم في الأوقات الصعبة",
}

# ── 1. MovieTweetings ─────────────────────────────────────
print("📥 Loading MovieTweetings...")
url = "https://raw.githubusercontent.com/sidooms/MovieTweetings/master/latest/movies.dat"
r = requests.get(url)
lines = r.text.strip().split("\n")

movie_rows = []
for line in lines:
    parts = line.split("::")
    if len(parts) < 3: continue
    movie_id, title, genres_raw = parts[0], parts[1], parts[2]
    year_match = re.search(r'\((\d{4})\)', title)
    year = int(year_match.group(1)) if year_match else 0
    if year < 1980: continue  # skip very old
    title_clean = re.sub(r'\s*\(\d{4}\)\s*$', '', title).strip()
    genres = [g.strip() for g in genres_raw.split("|") if g.strip()]
    
    mood_set = set()
    for g in genres:
        moods = MOVIE_GENRE_MOODS.get(g, [])
        mood_set.update(moods)
    if not mood_set: continue
    
    for mood in mood_set:
        movie_rows.append({
            "type": "movie", "title": title_clean,
            "description": f"فيلم من نوع: {', '.join(genres)}",
            "mood_tags": mood, "genre": genres[0],
            "rating": 3.8, "language": "en",
            "reason_ar": REASON_AR[mood]
        })

movies_df = pd.DataFrame(movie_rows).drop_duplicates(subset=["title","mood_tags"])
print(f"  ✅ {len(movies_df):,} movie-mood pairs")

# ── 2. Goodbooks-10k + tags ───────────────────────────────
print("📥 Loading Goodbooks-10k...")
base = "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master"

books = pd.read_csv(io.StringIO(requests.get(f"{base}/books.csv").text))
tags  = pd.read_csv(io.StringIO(requests.get(f"{base}/tags.csv").text))
book_tags = pd.read_csv(io.StringIO(requests.get(f"{base}/book_tags.csv").text))

# Join book_tags with tag names
book_tags = book_tags.merge(tags, on="tag_id")
# Group tags per book (top tags by count)
top_tags = (book_tags.sort_values("count", ascending=False)
            .groupby("goodreads_book_id")["tag_name"]
            .apply(lambda x: list(x.head(8)))
            .reset_index())

books = books.merge(top_tags, on="goodreads_book_id", how="left")
books["tag_name"] = books["tag_name"].apply(lambda x: x if isinstance(x, list) else [])

print(f"  ✅ {len(books):,} books loaded")

book_rows = []
for _, row in books.iterrows():
    title = str(row.get("title","")).strip()
    if not title or title == "nan": continue
    rating = float(str(row.get("average_rating", 3.5)) or 3.5)
    if rating < 3.5: continue
    
    tags_list = row.get("tag_name", []) or []
    mood_set = set()
    for tag in tags_list:
        tag_lower = tag.lower().replace(" ", "-")
        for key, moods in BOOK_GENRE_MOODS.items():
            if key in tag_lower or tag_lower in key:
                mood_set.update(moods)
                break
    
    if not mood_set:
        mood_set.add("neutral")
    
    genre = tags_list[0] if tags_list else "fiction"
    
    for mood in mood_set:
        book_rows.append({
            "type": "book", "title": title,
            "description": f"كتاب من نوع: {genre}",
            "mood_tags": mood, "genre": genre,
            "rating": round(rating, 2), "language": "en",
            "reason_ar": REASON_AR[mood]
        })

books_df = pd.DataFrame(book_rows).drop_duplicates(subset=["title","mood_tags"])
print(f"  ✅ {len(books_df):,} book-mood pairs")

# ── 3. Merge + Save ───────────────────────────────────────
print("\n🔀 Merging...")
combined = pd.concat([movies_df, books_df], ignore_index=True)
combined.insert(0, "id", range(1, len(combined)+1))

out_dir = Path("/home/claude/projects/v4-final/mindcare-fixed/ai-service/dataset")
out_dir.mkdir(parents=True, exist_ok=True)
out_path = out_dir / "mindcare_recommendations.csv"
combined.to_csv(out_path, index=False, encoding="utf-8-sig")

print(f"\n📊 Final Stats:")
print(f"  Total:  {len(combined):,} rows")
print(f"  Movies: {len(combined[combined.type=='movie']):,}")
print(f"  Books:  {len(combined[combined.type=='book']):,}")
print(f"\n  Per mood:")
for mood in ["happy","sad","anxious","stressed","depressed","angry","neutral"]:
    n = len(combined[combined.mood_tags==mood])
    print(f"    {mood:12s}: {n:,}")
print(f"\n✅ Saved: {out_path}")
print(f"   Size: {out_path.stat().st_size/1e6:.2f} MB")
print("\n📋 Sample:")
print(combined[["type","title","mood_tags","genre","rating"]].head(8).to_string(index=False))
