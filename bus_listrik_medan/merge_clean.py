"""Gabungkan raw 3 platform -> dataset terstruktur + cleaning awal.
Pakai: python merge_clean.py
Output: data/processed/dataset_bus_listrik_medan.csv / .json + cleaning_report.txt"""
import hashlib, html, re, unicodedata
import emoji
import pandas as pd
from config import *

SALT = "bus-listrik-medan"   # untuk anonimisasi username

# Pola spam/bot umum (judi online, jualan, promosi, ajakan kontak)
SPAM_PATTERNS = re.compile(
    r"\b(slot|gacor|maxwin|togel|judi|jp\s?\d+|deposit|bonus new member|pinjol|"
    r"jasa\s+(?:followers|like|pulsa)|jual|open\s?bo|order\s?(?:now|sekarang)|"
    r"cek\s+(?:bio|profil|profile)|link\s+(?:di\s+)?bio|dm\s+(?:me|saya|aja)|"
    r"wa\.me|whatsapp|t\.me|telegram|cuan|investasi|crypto|giveaway|"
    r"follow\s*(?:back|me|aku)|f4f|sfs|l4l)\b", re.I)
URL_RE = re.compile(r"(https?://\S+|www\.\S+|\b\w+\.(?:com|id|me|ly|xyz|vip|top)\S*)", re.I)
MENTION_RE = re.compile(r"@\w[\w.]*")
HASHTAG_RE = re.compile(r"#(\w+)")
REPEAT_CHAR = re.compile(r"(.)\1{2,}")           # "kereeeen" -> "kereen"
NONTEXT = re.compile(r"[^\w\s.,!?'\"%/()\-:;]", re.UNICODE)

def load_raw():
    frames = []
    for f in sorted(RAW_DIR.glob("raw_*.csv")):
        df = pd.read_csv(f, dtype=str, keep_default_na=False)
        frames.append(df)
        print(f"{f.name}: {len(df)} baris")
    if not frames:
        raise SystemExit("Belum ada file di data/raw/. Jalankan scraper dulu.")
    df = pd.concat(frames, ignore_index=True)
    for c in COLUMNS:
        if c not in df: df[c] = ""
    df["likes"] = pd.to_numeric(df["likes"], errors="coerce").fillna(0).astype(int)
    return df[COLUMNS]

def clean_text(t):
    t = html.unescape(str(t))
    t = unicodedata.normalize("NFKC", t)
    t = URL_RE.sub(" ", t)
    t = MENTION_RE.sub(" ", t)
    t = HASHTAG_RE.sub(r"\1", t)                  # simpan kata hashtag-nya
    t = emoji.replace_emoji(t, replace=" ")       # emoji dibuang dari text_clean
    t = REPEAT_CHAR.sub(r"\1\1", t)               # huruf berulang -> maks 2
    t = NONTEXT.sub(" ", t)                       # karakter khusus
    t = re.sub(r"([.,!?])\1+", r"\1", t)          # tanda baca berulang
    t = re.sub(r"\s+", " ", t).strip()
    return t

def extract_emoji(t):
    return "".join(e["emoji"] for e in emoji.emoji_list(str(t)))

def is_spam(raw, clean):
    if SPAM_PATTERNS.search(raw): return True
    if len(MENTION_RE.findall(raw)) >= 3: return True        # tag massal
    if len(URL_RE.findall(raw)) >= 1 and len(clean.split()) < 4: return True
    return False

def anon(u):
    return "u_" + hashlib.sha256((SALT + str(u)).encode()).hexdigest()[:10] if u else ""

def main():
    rep = []
    df = load_raw()
    rep.append(f"Total raw: {len(df)}")
    for p, n in df.platform.value_counts().items(): rep.append(f"  - {p}: {n}")

    df["text"] = df["text"].fillna("").astype(str)
    df["emoji"] = df["text"].map(extract_emoji)
    df["text_clean"] = df["text"].map(clean_text)

    n = len(df); df = df[df.text.str.strip() != ""]
    rep.append(f"Dihapus komentar kosong: {n - len(df)}")

    n = len(df); df = df.drop_duplicates(["platform", "comment_id"])
    rep.append(f"Dihapus duplikat (platform+comment_id): {n - len(df)}")

    spam = df.apply(lambda r: is_spam(r.text, r.text_clean), axis=1)
    rep.append(f"Dihapus bot/spam: {int(spam.sum())}")
    df = df[~spam]

    # komentar yang setelah dibersihkan terlalu pendek / tanpa huruf (mis. hanya emoji/tag)
    n = len(df)
    df = df[df.text_clean.str.contains(r"[A-Za-z]", regex=True) & (df.text_clean.str.len() >= 3)]
    rep.append(f"Dihapus tanpa teks bermakna (hanya emoji/tag/link): {n - len(df)}")

    # duplikat isi (copy-paste/bot) pada postingan yang sama oleh akun yang sama,
    # dan teks identik berulang >3x di seluruh dataset
    n = len(df)
    key = df.text_clean.str.lower()
    df = df[~df.assign(k=key).duplicated(["post_url", "username", "k"])]
    freq = df.text_clean.str.lower().map(df.text_clean.str.lower().value_counts())
    df = df[freq <= 3]
    rep.append(f"Dihapus duplikat isi / teks identik >3x: {n - len(df)}")

    df["username"] = df["username"].map(anon)     # anonimisasi
    df.insert(0, "id", range(1, len(df) + 1))
    cols = ["id", "platform", "post_url", "comment_id", "username", "text",
            "text_clean", "emoji", "likes", "created_at", "scraped_at"]
    df = df[cols].reset_index(drop=True)

    df.to_csv(OUT_DIR / "dataset_bus_listrik_medan.csv", index=False, encoding="utf-8-sig")
    df.to_json(OUT_DIR / "dataset_bus_listrik_medan.json", orient="records",
               force_ascii=False, indent=2)
    rep.append(f"Dataset akhir: {len(df)}")
    for p, n in df.platform.value_counts().items(): rep.append(f"  - {p}: {n}")
    (OUT_DIR / "cleaning_report.txt").write_text("\n".join(rep), encoding="utf-8")
    print("\n".join(rep))

if __name__ == "__main__":
    main()
