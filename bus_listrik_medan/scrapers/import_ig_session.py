"""Ambil sesi login Instagram dari Chrome debugging (yang sudah login) untuk instaloader.
Syarat: Chrome dibuka dengan --remote-debugging-port=9222 dan sudah login di instagram.com
Pakai : python scrapers/import_ig_session.py
Lalu  : python scrapers/scrape_instagram.py <username yang dicetak di sini>"""
import instaloader
from playwright.sync_api import sync_playwright

def main():
    with sync_playwright() as p:
        b = p.chromium.connect_over_cdp("http://localhost:9222")
        cookies = b.contexts[0].cookies("https://www.instagram.com")
    c = {x["name"]: x["value"] for x in cookies}
    if "sessionid" not in c:
        raise SystemExit("Belum login Instagram di Chrome debugging. "
                         "Buka instagram.com di jendela itu, login, lalu ulangi.")
    L = instaloader.Instaloader(quiet=False)
    L.context._session.cookies.update(c)
    username = L.test_login()
    if not username:
        raise SystemExit("Sesi tidak valid. Login ulang di Chrome lalu coba lagi.")
    L.context.username = username
    L.save_session_to_file()
    print(f"Sesi tersimpan untuk akun: {username}")
    print(f"Jalankan: python scrapers/scrape_instagram.py {username}")

if __name__ == "__main__":
    main()