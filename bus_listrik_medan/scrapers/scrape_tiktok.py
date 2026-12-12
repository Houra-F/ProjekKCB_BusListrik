"""TikTok: komentar dengan menyadap respons API internal saat halaman video di-scroll.
Input : data/input/tiktok_urls.txt
Siapkan: python scrapers/save_login.py tiktok  (sekali)
Pakai  : python scrapers/scrape_tiktok.py [--show]"""
import sys, time
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from playwright.sync_api import sync_playwright
from config import *

STATE = BASE / "data" / "state_tiktok.json"

def main(headless=True):
    rows, seen = [], set()
    with sync_playwright() as p:
        b = p.chromium.launch(headless=headless)
        ctx = b.new_context(storage_state=str(STATE) if STATE.exists() else None,
                            locale="id-ID")
        page = ctx.new_page()
        cur = {"url": ""}

        def on_resp(r):
            if "/api/comment/list" not in r.url and "/api/comment/list/reply" not in r.url:
                return
            try:
                data = r.json()
            except Exception:
                return
            for c in data.get("comments") or []:
                cid = c.get("cid")
                if cid in seen: continue
                seen.add(cid)
                ts = c.get("create_time")
                rows.append(row("tiktok", cur["url"], cid,
                    (c.get("user") or {}).get("unique_id"), c.get("text"),
                    c.get("digg_count"),
                    datetime.fromtimestamp(ts, timezone.utc).isoformat() if ts else None))
        page.on("response", on_resp)

        for url in read_urls("tiktok_urls.txt"):
            cur["url"] = url
            before = len(rows)
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(4000)
                # buka panel komentar bila belum terbuka
                btn = page.locator('[data-e2e="comment-icon"]')
                if btn.count(): btn.first.click()
                stale = 0
                while len(rows) - before < MAX_COMMENTS_PER_POST and stale < 4:
                    n0 = len(rows)
                    page.mouse.wheel(0, 4000)
                    page.evaluate("""() => document.querySelectorAll(
                        '[class*=DivCommentListContainer],[data-e2e=comment-list]')
                        .forEach(e => e.scrollBy(0, 5000))""")
                    time.sleep(SCROLL_PAUSE)
                    stale = stale + 1 if len(rows) == n0 else 0
                print(f"{url}: {len(rows) - before} komentar")
            except Exception as e:
                print(f"Gagal {url}: {e}")
        b.close()
    save_raw("tiktok", rows)

if __name__ == "__main__":
    main(headless="--show" not in sys.argv)
