import hashlib
import json
import math
import os
import re
import sys
from collections import Counter

import config
import llm

METODE = "hibrida" # "hibrida" | "dense" | "bm25"
RRF_K = 60                  
BM25_K1 = 1.5
BM25_B = 0.75
UKURAN_BATCH = 8           
AWALAN_QUERY = "search_query: " if "nomic" in config.MODEL_EMBEDDING else ""
AWALAN_DOKUMEN = "search_document: " if "nomic" in config.MODEL_EMBEDDING else ""
PATH_CACHE = getattr(config, "PATH_CACHE_EMBEDDING", config.ROOT / ".cache" / "embedding_chunk.json")

STOPWORD = set("""
yang dan di ke dari untuk dengan pada adalah apakah apa bagaimana berapa kapan siapa mengapa kenapa
dalam atau juga ini itu akan dapat bisa harus sudah telah oleh sebagai jika maka tetapi namun karena
agar saat ketika lebih tidak ya ada para suatu seorang saya kita mereka nya
the a an of to in is are was were be by for on at and or as with that this it its from if then
""".split())


def _token(teks):
    """Huruf kecil; nomor butir seperti '1.4.1' dan ID seperti 'r3' dijaga utuh."""
    token = re.findall(r"[a-z0-9]+(?:\.[a-z0-9]+)*", teks.lower())
    return [t for t in token if t not in STOPWORD]


def _peringkat_bm25(pertanyaan, chunks):
    """Kembalikan list skor BM25 (sejajar dengan `chunks`). Statistik dihitung hanya dari `chunks` yang diberikan."""
    dokumen = [_token(c["teks"]) for c in chunks]
    n = len(dokumen)
    rata = (sum(len(d) for d in dokumen) / n) or 1.0
    df = Counter(t for d in dokumen for t in set(d))
    kueri = _token(pertanyaan)

    skor = []
    for d in dokumen:
        tf = Counter(d)
        s = 0.0
        for t in set(kueri):
            if t not in tf:
                continue
            idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
            s += idf * tf[t] * (BM25_K1 + 1) / (tf[t] + BM25_K1 * (1 - BM25_B + BM25_B * len(d) / rata))
        skor.append(s)
    return skor

_cache = None


def _muat_cache():
    global _cache
    if _cache is None:
        try:
            with open(PATH_CACHE, encoding="utf-8") as f:
                _cache = json.load(f)
        except (OSError, ValueError):
            _cache = {}
    return _cache


def _simpan_cache():
    PATH_CACHE.parent.mkdir(parents=True, exist_ok=True)
    sementara = str(PATH_CACHE) + ".tmp"
    with open(sementara, "w", encoding="utf-8") as f:
        json.dump(_cache, f)
    os.replace(sementara, PATH_CACHE)


def _vektor_banyak(daftar_teks):
    """Panggil llm.embed (menerima list teks) dan kembalikan list vektor ternormalisasi."""
    hasil = llm.embed(daftar_teks)
    if isinstance(hasil, dict):
        hasil = hasil.get("embeddings") or hasil.get("embedding")
    if hasil and not isinstance(hasil[0], (list, tuple)):   # satu vektor saja
        hasil = [hasil]
    if len(hasil) != len(daftar_teks):
        raise RuntimeError(f"embed mengembalikan {len(hasil)} vektor untuk {len(daftar_teks)} teks")
    keluar = []
    for v in hasil:
        v = [float(x) for x in v]
        norma = math.sqrt(sum(x * x for x in v)) or 1.0
        keluar.append([x / norma for x in v])
    return keluar


def _kunci(chunk):
    """Kunci cache memuat nama model, jadi ganti model embedding = hitung ulang."""
    return hashlib.sha1(f"{config.MODEL_EMBEDDING}\n{chunk['teks']}".encode("utf-8")).hexdigest()


def _siapkan_embedding(chunks):
    """Hitung embedding chunk yang belum ada di cache, per batch, dengan progres. Cache disimpan tiap batch."""
    cache = _muat_cache()
    belum = [c for c in chunks if _kunci(c) not in cache]
    if not belum:
        return
    print(f"[retrieval] menghitung embedding {len(belum)} chunk dengan {config.MODEL_EMBEDDING} "
          f"(hanya sekali; pemuatan model pertama bisa lambat)...", file=sys.stderr, flush=True)
    for i in range(0, len(belum), UKURAN_BATCH):
        batch = belum[i:i + UKURAN_BATCH]
        for c, v in zip(batch, _vektor_banyak([AWALAN_DOKUMEN + c["teks"] for c in batch])):
            cache[_kunci(c)] = v
        _simpan_cache()
        print(f"[retrieval]   {min(i + UKURAN_BATCH, len(belum))}/{len(belum)}", file=sys.stderr, flush=True)


def _skor_dense(pertanyaan, chunks):
    _siapkan_embedding(chunks)
    cache = _muat_cache()
    q = _vektor_banyak([AWALAN_QUERY + pertanyaan])[0]
    return [sum(a * b for a, b in zip(q, cache[_kunci(c)])) for c in chunks]


def _urutan(skor):
    """Indeks diurutkan dari skor terbesar; seri dipecahkan berdasarkan urutan asli (deterministik)."""
    return sorted(range(len(skor)), key=lambda i: (-skor[i], i))


def cari_chunk(pertanyaan, chunks, k=config.JUMLAH_CHUNK):
    """
    Kembalikan paling banyak `k` chunk (dict aslinya, tidak diubah) yang paling relevan.
    Hanya chunk di `chunks` yang dipertimbangkan, sehingga chunk yang dikecualikan tidak mungkin terambil.
    """
    if not chunks:
        return []

    daftar = []
    if METODE in ("hibrida", "dense"):
        daftar.append(_urutan(_skor_dense(pertanyaan, chunks)))
    if METODE in ("hibrida", "bm25"):
        bm25 = _peringkat_bm25(pertanyaan, chunks)
        if METODE == "bm25" or any(s > 0 for s in bm25):   # BM25 tanpa kecocokan kata tidak memberi sinyal
            daftar.append(_urutan(bm25))
    if not daftar:
        raise ValueError(f"METODE retrieval tidak dikenal: {METODE!r}")

    rrf = Counter()
    for urutan in daftar:
        for peringkat, i in enumerate(urutan, start=1):
            rrf[i] += 1.0 / (RRF_K + peringkat)
    terbaik = sorted(rrf, key=lambda i: (-rrf[i], i))[:k]
    return [chunks[i] for i in terbaik]


if __name__ == "__main__":
    import korpus

    pertanyaan = " ".join(sys.argv[1:]) or "Apakah norma dari turnamen 13 babak dihitung penuh?"
    for c in cari_chunk(pertanyaan, korpus.muat_chunk()):
        print(c["id"], "|", c["teks"][:100].replace("\n", " "))
