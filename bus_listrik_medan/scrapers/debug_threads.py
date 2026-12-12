"""Diagnosa satu link Threads yang hasilnya 0/kurang: lihat data apa yang sebenarnya diterima.
Pakai: python scrapers/debug_threads.py <url_threads> ["potongan teks komentar yang terlihat di halaman"]
Contoh: python scrapers/debug_threads.py https://www.threads.com/share/BADdvXQlnm "k5 k3 bestsellerr"
Syarat: Chrome debugging terbuka dan sudah login Threads. Hanya membuka 1 halaman."""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))
from playwright.sync_api import sync_playwright
from scrape_threads import walk, parse_embedded, SCRIPT_RE

def show(label, text, needle, width=260):
    i = text.lower().find(needle.lower())
    if i < 0:
        print(f"  [{label}] teks '{needle}' TIDAK ditemukan")
        return
    snippet = text[max(0, i - width): i + width].replace("\n", " ")
    print(f"  [{label}] teks ditemukan, konteks sekitarnya:\n    ...{snippet}...")

def main(url, needle):
    graphql = []
    with sync_playwright() as p:
        b = p.chromium.connect_over_cdp("http://localhost:9222")
        page = b.contexts[0].new_page()

        def on_resp(r):
            if "graphql" in r.url:
                try:
                    t = r.text()
                except Exception:
                    return
                graphql.append((r.url.split("?")[0][-40:], r.status, t))
        page.on("response", on_resp)
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(8000)
        for _ in range(3):
            page.mouse.wheel(0, 4000)
            page.wait_for_timeout(2000)
        html = page.content()
        final = page.url
        page.close()

    print("\n=== HASIL DIAGNOSA ===")
    print("URL akhir:", final)
    scripts = SCRIPT_RE.findall(html)
    print(f"Tag <script> JSON: {len(scripts)}; mengandung 'caption': "
          f"{sum('\"caption\"' in s for s in scripts)}")
    print(f"Post terbaca parser dari HTML: {len(list(parse_embedded(html)))}")
    print(f"Respons graphql: {len(graphql)}")
    n_walk = 0
    for u, st, t in graphql:
        try:
            import json
            n = len(list(walk(json.loads(t))))
        except Exception:
            n = -1
        n_walk += max(n, 0)
        print(f"  - ...{u} status={st} ukuran={len(t)} post_terbaca={n} "
              f"mengandung_teks={needle.lower() in t.lower()}")
    print(f"Total post terbaca dari graphql: {n_walk}")
    print("Cari teks komentar yang kamu lihat di halaman:")
    show("HTML", html, needle)
    for u, st, t in graphql:
        if needle.lower() in t.lower():
            show(f"graphql ...{u}", t, needle)
            break

if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "bus listrik")