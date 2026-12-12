"""Konfigurasi bersama untuk semua scraper (Orang 1)."""
import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).parent
INPUT_DIR = BASE / "data" / "input"
RAW_DIR = BASE / "data" / "raw"
OUT_DIR = BASE / "data" / "processed"
for d in (INPUT_DIR, RAW_DIR, OUT_DIR):
    d.mkdir(parents=True, exist_ok=True)

# Skema kolom seragam untuk semua platform (kontrak data ke Orang 2 s/d 5)
COLUMNS = ["platform", "post_url", "comment_id", "username", "text",
           "likes", "created_at", "scraped_at"]

MAX_COMMENTS_PER_POST = 1000   # batas per postingan, naikkan bila perlu
SCROLL_PAUSE = 2.0             # detik antar scroll (jangan terlalu cepat)

def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def read_urls(filename):
    """Baca daftar URL postingan dari data/input/<filename>, abaikan baris kosong/#."""
    p = INPUT_DIR / filename
    if not p.exists():
        raise SystemExit(f"File {p} belum ada. Buat dan isi satu URL per baris.")
    return [l.strip() for l in p.read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")]

def row(platform, post_url, comment_id, username, text, likes, created_at):
    return {"platform": platform, "post_url": post_url,
            "comment_id": str(comment_id), "username": username or "",
            "text": (text or "").strip(), "likes": int(likes or 0),
            "created_at": created_at, "scraped_at": now_iso()}

def save_raw(platform, rows):
    import pandas as pd
    df = pd.DataFrame(rows, columns=COLUMNS)
    path = RAW_DIR / f"raw_{platform}.csv"
    df.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"[{platform}] {len(df)} komentar disimpan -> {path}")
