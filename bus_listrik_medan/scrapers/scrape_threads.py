"""Threads: balasan/komentar dengan menyadap respons GraphQL saat halaman di-scroll.
Input : data/input/threads_urls.txt
Siapkan: python scrapers/save_login.py threads  (sekali)
Pakai  : python scrapers/scrape_threads.py [--show]"""
import sys, time
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from playwright.sync_api import sync_playwright
from config import *

STATE = BASE / "data" / "state_threads.json"

def walk(o):
    """Telusuri JSON rekursif, hasilkan dict yang tampak seperti sebuah post."""
    if isinstance(o, dict):
        cap = o.get("caption")
        if isinstance(cap, dict) and cap.get("text") and o.get("pk") and o.get("user"):
            yield o
        for v in o.values():
            yield from walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v)

def main(headless=True):
    rows, seen = [], set()
    with sync_playwright() as p:
        b = p.chromium.launch(headless=headless)
        ctx = b.new_context(storage_state=str(STATE) if STATE.exists() else None,
                            locale="id-ID")
        page = ctx.new_page()
        cur = {"url": "", "main_pk": None}

        def on_resp(r):
            if "/graphql/query" not in r.url and "/api/graphql" not in r.url:
                return
            try:
                data = r.json()
            except Exception:
                return
            for post in walk(data):
                pk = str(post["pk"])
                if pk in seen: continue
                seen.add(pk)
                ts = post.get("taken_at")
                rows.append(row("threads", cur["url"], pk,
                    post["user"].get("username"), post["caption"]["text"],
                    post.get("like_count"),
                    datetime.fromtimestamp(ts, timezone.utc).isoformat() if ts else None))
        page.on("response", on_resp)

        for url in read_urls("threads_urls.txt"):
            cur["url"] = url
            before = len(rows)
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(4000)
                stale = 0
                while len(rows) - before < MAX_COMMENTS_PER_POST and stale < 4:
                    n0 = len(rows)
                    page.mouse.wheel(0, 5000)
                    time.sleep(SCROLL_PAUSE)
                    stale = stale + 1 if len(rows) == n0 else 0
                print(f"{url}: {len(rows) - before} item (termasuk post utama)")
            except Exception as e:
                print(f"Gagal {url}: {e}")
        b.close()
    save_raw("threads", rows)

if __name__ == "__main__":
    main(headless="--show" not in sys.argv)
