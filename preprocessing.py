import re
import sys
import unicodedata
import pandas as pd
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory

INPUT, KAMUS, OUTPUT = "dataset_bus_listrik.csv", "kamus_slang_medan.csv", "hasil_preprocessing.csv"

kamus = pd.read_csv(KAMUS)
FRASA = {s: b for s, b in zip(kamus.slang, kamus.baku) if " " in s}
SLANG = {s: b for s, b in zip(kamus.slang, kamus.baku) if " " not in s}

SIFAT = set("susah bagus keren hancur lama jauh enak nyaman panas dingin sesak sesek sayang ramai rame "
            "penuh macet lambat cepat mantap suka senang murah mahal parah sempit banyak menyala".split())

EMOJI = {"emoji_senang": "😍🥰😊👍👏🔥❤🤩🙌", "emoji_tawa": "😂🤣😁😆😅",
         "emoji_sedih": "😢😭🥲😔😞😰", "emoji_marah": "😡🤬😠😤👎😒"}

PENTING = set("tidak belum bukan jangan tanpa tapi tetapi namun bisa harus seharusnya agak amat".split())
STOPWORD = set(StopWordRemoverFactory().get_stop_words())
STOPWORD |= set("nya min mimin kak kakak abang bang pak buk bu sih dong donk deh nih ni tu tuh lah kah pun "
                "yah yaa wak ku si kan mah loh lho kok wkwk wkwkw wkwkwk hehe".split())
STOPWORD -= PENTING

LINDUNGI = set("belawan binjai amplas tembung marelan pakam tuntungan teladan pancing medan merdeka "
               "pinang baris semarang".split())

stemmer = StemmerFactory().create_stemmer()
KAMUS_DASAR = stemmer.delegatedStemmer.dictionary

KOREKSI = {"kerusakan": "rusak", "perawatan": "rawat", "pengen": "ingin", "pengennya": "ingin",
           "seneng": "senang", "sesek": "sesak", "lemot": "lambat", "makasi": "terima kasih",
           "percut": "percut", "bali": "bali", "kuantan": "kuantan", "sekedar": "sekadar",
           "ditangan": "tangan", "pejalan": "jalan", "delitua": "delitua", "sekaki": "sekaki"}
cache = {}


def case_folding(teks):
    return unicodedata.normalize("NFKC", str(teks)).lower()   


def bersihkan(teks):
    teks = re.sub(r"https?://\S+|@[\w.]+|#", " ", teks)
    teks = re.sub(r"\be[\s-]?(money|toll?)\b", r"e\1", teks)       
    teks = re.sub(r"\b(\d+)\s*x\b", r"\1 kali", teks)          
    teks = re.sub(r"\bk\s?([1-9])\b", r"koridor\1", teks)      
    teks = re.sub(r"[^a-z0-9\s]", " ", teks)
    return teks   # angka dipertahankan


def tokenizing(teks):
    return teks.split()


def rapikan_huruf(kata):
    kata = re.sub(r"([a-z])\1{2,}", r"\1", kata)   
    if kata in SLANG or KAMUS_DASAR.contains(kata):
        return kata
    pendek = re.sub(r"([a-z])\1+", r"\1", kata)
    akhir = re.sub(r"([a-z])\1$", r"\1", kata)
    for calon in (akhir, pendek):
        if calon != kata and (calon in SLANG or calon in STOPWORD or KAMUS_DASAR.contains(calon)
                              or calon in ("keren", "ngerti", "nyoba")):
            return calon
    return kata


def normalisasi(tokens):
    teks = " ".join(rapikan_huruf(t) for t in tokens)
    for slang, baku in FRASA.items():
        teks = re.sub(rf"\b{slang}\b", baku, teks)
    hasil = []
    for t in teks.split():
        sebelum = hasil[-1] if hasil else ""
        if t in ("kali", "kli", "x") and sebelum in SIFAT:     
            hasil.append("sangat")
        else:
            hasil.extend(SLANG.get(t, t).split())
    return hasil


def hapus_stopword(tokens):
    return [t for t in tokens if t not in STOPWORD and len(t) > 1]


def stemming(tokens):
    for t in tokens:
        if t not in cache:
            if t in LINDUNGI or t.startswith("koridor"):
                cache[t] = t
            else:
                cache[t] = KOREKSI.get(t) or stemmer.stem(t)
    return [cache[t] for t in tokens]


def token_emoji(teks):
    return [label for label, daftar in EMOJI.items() if any(e in str(teks) for e in daftar)]


def proses(teks):
    t = {"1_case_folding": case_folding(teks)}
    t["2_cleaning"] = " ".join(bersihkan(t["1_case_folding"]).split())
    t["3_tokenizing"] = tokenizing(t["2_cleaning"])
    t["4_normalisasi"] = normalisasi(t["3_tokenizing"])
    t["5_stopword"] = hapus_stopword(t["4_normalisasi"])
    t["6_stemming"] = stemming(t["5_stopword"])
    t["7_emoji"] = token_emoji(teks)
    return t


def main():
    if "--demo" in sys.argv:
        teks = sys.argv[-1]
        print("INPUT:", teks)
        for nama, nilai in proses(teks).items():
            print(f"{nama:16}: {nilai}")
        return

    df = pd.read_csv(INPUT)
    hasil = [proses(t) for t in df["text"]]
    df["tokens"] = [" ".join(h["4_normalisasi"]) for h in hasil]
    df["text_final"] = [" ".join(h["6_stemming"] + h["7_emoji"]) for h in hasil]
    df["kosong"] = df["text_final"].eq("")
    df.to_csv(OUTPUT, index=False, encoding="utf-8-sig")
    print(f"Selesai: {len(df)} baris -> {OUTPUT}")
    print(f"Baris kosong setelah diproses: {df.kosong.sum()}")


if __name__ == "__main__":
    main()