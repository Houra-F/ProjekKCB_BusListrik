"""Instagram: komentar dari daftar postingan via instaloader.
Input : data/input/instagram_urls.txt (URL post/reel berita/pemkot)
Pakai : python scrapers/scrape_instagram.py <username_ig_anda>
Disarankan pakai akun cadangan, bukan akun utama."""
import re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import instaloader
from config import *

def shortcode(url):
    m = re.search(r"instagram\.com/(?:[\w.]+/)?(?:p|reel|tv)/([\w-]+)", url)
    return m.group(1) if m else None

def main(login_user):
    L = instaloader.Instaloader(quiet=True, download_pictures=False,
                                download_videos=False, save_metadata=False)
    try:
        L.load_session_from_file(login_user)
    except FileNotFoundError:
        L.interactive_login(login_user)      # minta password sekali di terminal
        L.save_session_to_file()
    rows = []
    for url in read_urls("instagram_urls.txt"):
        sc = shortcode(url)
        if not sc:
            print("URL dilewati:", url); continue
        try:
            post = instaloader.Post.from_shortcode(L.context, sc)
            n = 0
            for c in post.get_comments():
                for cm in [c, *c.answers]:   # komentar + balasan
                    rows.append(row("instagram", url, cm.id, cm.owner.username,
                                    cm.text, cm.likes_count, cm.created_at_utc.isoformat()))
                    n += 1
                if n >= MAX_COMMENTS_PER_POST: break
            print(f"{url}: {n} komentar")
        except Exception as e:
            print(f"Gagal {url}: {e}")
        time.sleep(5)                         # jeda agar tidak diblokir
    save_raw("instagram", rows)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Pakai: python scrapers/scrape_instagram.py <username_ig>")
    main(sys.argv[1])
