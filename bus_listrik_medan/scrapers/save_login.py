"""Login manual sekali, simpan sesi browser agar scraper bisa memakainya.
Pemakaian: python scrapers/save_login.py tiktok   (atau threads)
Browser terbuka -> login sendiri -> tekan Enter di terminal."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

URLS = {"tiktok": "https://www.tiktok.com/login",
        "threads": "https://www.threads.net/login"}

if __name__ == "__main__":
    plat = sys.argv[1] if len(sys.argv) > 1 else ""
    if plat not in URLS:
        raise SystemExit("Pakai: python scrapers/save_login.py [tiktok|threads]")
    out = Path(__file__).parent.parent / "data" / f"state_{plat}.json"
    with sync_playwright() as p:
        b = p.chromium.launch(headless=False)
        ctx = b.new_context()
        ctx.new_page().goto(URLS[plat])
        input("Selesai login? Tekan Enter di sini...")
        ctx.storage_state(path=str(out))
        b.close()
    print("Sesi disimpan:", out)
