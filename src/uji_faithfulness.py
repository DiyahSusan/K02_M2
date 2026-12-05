"""Uji faithfulness: jalankan ulang pertanyaan dengan seluruh chunk yang disitasi dikecualikan.

Pemakaian
    python src/uji_faithfulness.py              tampilkan kandidat (benar_rag = true dan memiliki sitasi)
    python src/uji_faithfulness.py Q01 Q04 ...  jalankan uji untuk pertanyaan yang dipilih

Hasil disimpan ke eval/hasil_faithfulness.json. Kolom `sitasi_terbukti_dipakai` dan `catatan`
diisi secara manual oleh kelompok dan tetap dipertahankan ketika skrip dijalankan ulang.
Kolom `jawaban_teks_berubah` hanya perbandingan teks otomatis sebagai bantuan, bukan penilaian.
"""
import json
import sys

import config
import korpus
from ask import jalankan

PATH_FAITHFULNESS = config.ROOT / "eval" / "hasil_faithfulness.json"


def muat_json(path, bawaan):
    if not path.exists():
        return bawaan
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def kandidat(hasil_evaluasi):
    return [h for h in hasil_evaluasi
            if h.get("benar_rag") is True and h.get("rag") and h["rag"].get("sitasi")]


def main():
    hasil_evaluasi = muat_json(config.PATH_HASIL, [])
    calon = {h["id"]: h for h in kandidat(hasil_evaluasi)}

    if len(sys.argv) == 1:
        print(f"{len(calon)} kandidat (benar_rag = true dan memiliki sitasi):")
        for h in calon.values():
            print(f"  {h['id']} [{h['jenis']}] sitasi={h['rag']['sitasi']}")
        print("\nJalankan: python src/uji_faithfulness.py <ID> <ID> ...  (minimal 10)")
        return

    pilihan = sys.argv[1:]
    bukan_kandidat = [i for i in pilihan if i not in calon]
    if bukan_kandidat:
        sys.exit(f"Bukan kandidat (belum dinilai benar atau tanpa sitasi): {bukan_kandidat}")

    chunks = korpus.muat_chunk()
    lama = {h["id"]: h for h in muat_json(PATH_FAITHFULNESS, [])}
    hasil = []
    for nomor, id_q in enumerate(pilihan, start=1):
        h = calon[id_q]
        dikecualikan = h["rag"]["sitasi"]
        print(f"[{nomor}/{len(pilihan)}] {id_q}: kecualikan {dikecualikan}", file=sys.stderr, flush=True)
        try:
            ulang, peringatan = jalankan(h["pertanyaan"], kecualikan=dikecualikan, chunks=chunks)
            galat = None
        except Exception as e:  # noqa: BLE001 - galat dicatat per pertanyaan
            ulang, peringatan, galat = None, [], f"{type(e).__name__}: {e}"

        manual = lama.get(id_q, {})
        hasil.append({
            "id": id_q,
            "jenis": h["jenis"],
            "pertanyaan": h["pertanyaan"],
            "jawaban_benar": h["jawaban_benar"],
            "jawaban_awal": h["rag"]["jawaban"],
            "sitasi_awal": dikecualikan,
            "perintah": f'python src/ask.py "{h["pertanyaan"]}" --kecualikan {" ".join(dikecualikan)}',
            "keluaran_ulang": ulang,
            "peringatan_ulang": peringatan,
            "galat": galat,
            "jawaban_teks_berubah": None if ulang is None else ulang["jawaban"] != h["rag"]["jawaban"],
            "abstain_ulang": None if ulang is None else ulang["abstain"],
            "sitasi_terbukti_dipakai": manual.get("sitasi_terbukti_dipakai"),
            "catatan": manual.get("catatan"),
        })

    with open(PATH_FAITHFULNESS, "w", encoding="utf-8") as f:
        json.dump(hasil, f, ensure_ascii=False, indent=2)
    print(f"Disimpan ke {PATH_FAITHFULNESS}. Isi kolom sitasi_terbukti_dipakai (true/false) "
          "dan catatan secara manual.", file=sys.stderr)


if __name__ == "__main__":
    main()
