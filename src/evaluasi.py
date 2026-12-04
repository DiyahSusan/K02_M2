import json
import sys
import time

import config
import korpus
from ask import jalankan

JENIS_VALID = {"cq", "parafrase", "twist", "tak_terjawab", "multi_sumber"}
KOLOM_WAJIB = ("id", "jenis", "pertanyaan", "jawaban_benar", "aturan_terkait", "sumber_terkait")


def muat_pertanyaan(path=config.PATH_PERTANYAAN):
    with open(path, encoding="utf-8") as f:
        daftar = json.load(f)
    ids = set()
    for i, q in enumerate(daftar):
        for kolom in KOLOM_WAJIB:
            if kolom not in q:
                raise ValueError(f"Pertanyaan ke-{i} tidak memiliki kolom '{kolom}'")
        if q["jenis"] not in JENIS_VALID:
            raise ValueError(f"Pertanyaan {q['id']} memiliki jenis '{q['jenis']}' yang tidak valid")
        if q["id"] in ids:
            raise ValueError(f"ID pertanyaan '{q['id']}' muncul lebih dari sekali")
        ids.add(q["id"])
    return daftar


def muat_hasil_lama(path=config.PATH_HASIL):
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return {h["id"]: h for h in json.load(f)}


def _coba(fungsi):
    try:
        return fungsi(), None
    except Exception as e:  # galat dicatat per pertanyaan (noqa: BLE001)
        return None, f"{type(e).__name__}: {e}"


def main():
    daftar = muat_pertanyaan()
    chunks = korpus.muat_chunk()
    hasil_lama = muat_hasil_lama()
    hasil = []
    jumlah_galat = 0

    for nomor, q in enumerate(daftar, start=1):
        mulai = time.time()
        print(f"[{nomor}/{len(daftar)}] Menjalankan {q['id']}", file=sys.stderr, flush=True)

        rag, galat_rag = _coba(lambda: jalankan(q["pertanyaan"], chunks=chunks))
        keluaran_rag, peringatan = rag if rag else (None, [])
        tanpa, galat_tanpa = _coba(lambda: jalankan(q["pertanyaan"], tanpa_retrieval=True))
        keluaran_tanpa = tanpa[0] if tanpa else None

        for jenis, galat in (("RAG", galat_rag), ("tanpa retrieval", galat_tanpa)):
            if galat:
                jumlah_galat += 1
                print(f"    [GALAT] {jenis}: {galat}", file=sys.stderr, flush=True)
        print(f"    selesai dalam {time.time() - mulai:.1f} detik", file=sys.stderr, flush=True)

        lama = hasil_lama.get(q["id"], {})
        hasil.append({
            **q,
            "rag": keluaran_rag,
            "peringatan_rag": peringatan,
            "galat_rag": galat_rag,
            "tanpa_retrieval": keluaran_tanpa["jawaban"] if keluaran_tanpa else None,
            "galat_tanpa_retrieval": galat_tanpa,
            "benar_rag": lama.get("benar_rag"),
            "benar_tanpa_retrieval": lama.get("benar_tanpa_retrieval"),
            "kategori_kesalahan": lama.get("kategori_kesalahan"),
            "catatan": lama.get("catatan"),
        })

    with open(config.PATH_HASIL, "w", encoding="utf-8") as f:
        json.dump(hasil, f, ensure_ascii=False, indent=2)
    print(f"Hasil disimpan ke {config.PATH_HASIL}. Isi kolom benar_rag, benar_tanpa_retrieval, "
          "dan kategori_kesalahan secara manual.", file=sys.stderr)
    if jumlah_galat:
        print(f"[PERHATIAN] {jumlah_galat} pemanggilan gagal. Cek kolom galat_rag dan "
              "galat_tanpa_retrieval, lalu jalankan ulang setelah penyebabnya diperbaiki.", file=sys.stderr)


if __name__ == "__main__":
    main()
