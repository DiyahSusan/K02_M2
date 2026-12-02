import sys

import config
import korpus
import retrieval

UJI = [
    ("Berapa rating minimal agar gelar langsung FM diberikan secara final?",
     ["R8:", "0.6.2 For a direct title"]),
    ("Apa konsekuensinya bagi pemain yang melanggar aturan Fair Play pada suatu turnamen?",
     ["R10:", "1. R10"]),
    ("Jika sebuah turnamen berlangsung 15 babak, berapa partai yang dihitung untuk norma?",
     ["R12:"]),
    ("Berapa jumlah partai minimal dari turnamen agar norma dapat dipakai untuk aplikasi gelar?",
     ["R3:", "1.5.1 Norms in events"]),
    ("Berapa kali pemain boleh memakai aturan norma 9 partai meski kehilangan satu partai karena WO atau bye?",
     ["R5:", "R6:"]),
    ("Apa yang terjadi pada gelar GM seorang pemain yang normanya dicabut karena Fair Play sehingga partainya kurang dari 27?",
     ["R11:", "R3:"]),
    ("Pemain mendapat gelar langsung tetapi ratingnya belum mencapai minimum. Gelar apa yang ia terima?",
     ["R7:", "R8:"]),
    ("Berapa rating minimal yang pernah dicapai pemain untuk mengajukan gelar IM melalui norma?",
     ["R4:", "1.5.3 To have achieved"]),
]


def recall(pertanyaan, wajib, chunks, k):
    teks = [c["teks"] for c in retrieval.cari_chunk(pertanyaan, chunks, k)]
    ketemu = [w for w in wajib if any(w in t for t in teks)]
    return ketemu, [w for w in wajib if w not in ketemu]


def main():
    k = int(sys.argv[1]) if len(sys.argv) > 1 else config.JUMLAH_CHUNK
    chunks = korpus.muat_chunk()
    print(f"{len(chunks)} chunk, k={k}, model embedding={config.MODEL_EMBEDDING}\n")

    total = sum(len(w) for _, w in UJI)
    for metode in ("bm25", "dense", "hibrida"):
        retrieval.METODE = metode
        ketemu_total, luput = 0, []
        for pertanyaan, wajib in UJI:
            ketemu, hilang = recall(pertanyaan, wajib, chunks, k)
            ketemu_total += len(ketemu)
            if hilang:
                luput.append((pertanyaan, hilang))
        print(f"== {metode:8} recall {ketemu_total}/{total} ({ketemu_total / total:.0%})")
        for pertanyaan, hilang in luput:
            print(f"   luput {hilang}  <- {pertanyaan[:70]}")

    # Pengecualian: chunk yang dibuang tidak boleh terambil.
    retrieval.METODE = "hibrida"
    sisa = [c for c in chunks if not c["teks"].startswith("R12:")]
    terambil = retrieval.cari_chunk(UJI[2][0], sisa, k)
    assert all(not c["teks"].startswith("R12:") for c in terambil)
    print("\nPengecualian chunk (R12 dibuang): OK, top-3 sekarang:")
    for c in terambil[:3]:
        print("  ", c["id"], "|", c["teks"][:90].replace("\n", " "))


if __name__ == "__main__":
    main()
