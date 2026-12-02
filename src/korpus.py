import json
import re
import sys
from collections import Counter

import config

POLA_ID_CHUNK = re.compile(r"^S\d+_c\d+$")

MAKS_CHAR = 1200      
MAKS_ANNEX = 1600     
MIN_CHAR = 250        

KONFIG_BACA = {
    "S1": {
        "crop": (185, 40, 590, 735),
        "awal_halaman1": "Applied",
        "tandai_butir": True,
        "celah_kolom": 30,
        "paragraf": True,
    },
    "S2": {"paragraf": True},
}

PENANDA_BUTIR = "§"
BARIS_UTUH = "\u2063"   
POLA_NOMOR = re.compile(r"^\d+(?:\.\d+)*[a-z]?\.?$")

POLA_TABEL_ANNEX = re.compile(r"^\d+ rounds\b.*\|\s*GM\b")
POLA_BUTIR_S1 = re.compile(r"^(?:§|\d+ rounds\b.*\|\s*GM\b)")
POLA_JUDUL_S1 = re.compile(r"^\d+(?:\.\d+)?\.?\s+\S")

POLA_BUTIR_S2 = re.compile(r"^\s*(?:\d+\.\s*)?R\d+\s*$")

POLA_NOMOR_HALAMAN = re.compile(
    r"^\s*(?:(?:page|halaman|hal\.?)\s*)?\d+(?:\s*(?:of|/|dari)\s*\d+)?\s*$",
    re.IGNORECASE,
)
POLA_BARIS_BUTIR = re.compile(r"^\s*(?:\(?[a-z0-9]{1,3}[\).]|[-•*●▪])\s+\S", re.IGNORECASE)

def _item_teks(halaman, konfig):
    tandai = konfig.get("tandai_butir", False)
    celah = konfig.get("celah_kolom")

    kata = halaman.extract_words(x_tolerance=2, y_tolerance=2)
    kata.sort(key=lambda w: (round(w["top"]), w["x0"]))
    baris, kunci = [], None
    for w in kata:
        if kunci is None or abs(w["top"] - kunci) > 3:
            baris.append([])
            kunci = w["top"]
        baris[-1].append(w)

    hasil = []
    for ws in baris:
        ws.sort(key=lambda w: w["x0"])
        butir = tandai and len(ws) > 1 and POLA_NOMOR.match(ws[0]["text"]) and ws[1]["x0"] - ws[0]["x1"] >= 8
        judul_annex = tandai and ws[0]["text"] == "Annex"
        potongan = [ws[0]["text"]]
        for i in range(1, len(ws)):
            pemisah = " "
            if celah and not (butir and i == 1) and ws[i]["x0"] - ws[i - 1]["x1"] >= celah:
                pemisah = " | "
            potongan.append(pemisah + ws[i]["text"])
        teks = "".join(potongan)
        if butir or judul_annex:
            teks = PENANDA_BUTIR + teks
        hasil.append((ws[0]["top"], teks))
    return hasil


def _item_tabel(halaman, tabel):
    hasil = []
    for t in tabel:
        isi = t.extract()
        for baris_tabel, sel in zip(t.rows, isi):
            sel = [" ".join((s or "").split()) for s in sel]
            sel = [s for s in sel if s]
            token_sel = sum(len(s.split()) for s in sel)
            x0, atas, x1, bawah = baris_tabel.bbox
            pita = (halaman.bbox[0], atas, halaman.bbox[2], bawah)   # selebar halaman: angka di tepi kanan ikut terbaca
            kata = halaman.crop(pita, strict=False).extract_words(x_tolerance=2)
            if len(kata) > token_sel:
                kata.sort(key=lambda w: w["x0"])
                teks = BARIS_UTUH + " ".join(w["text"] for w in kata)
            else:
                teks = " | ".join(sel)
            if teks.strip():
                hasil.append((baris_tabel.bbox[1], teks))
    return hasil


def _susun_halaman(item_teks, item_tabel, paragraf):
    item = [(t, s, False) for t, s in item_teks] + [(t, s, True) for t, s in item_tabel]
    item.sort(key=lambda x: x[0])
    batas = None
    if paragraf:
        celah = [round((b[0] - a[0]) * 2) / 2 for a, b in zip(item, item[1:]) if not a[2] and not b[2]]
        celah = [c for c in celah if c > 0]
        if celah:
            batas = Counter(celah).most_common(1)[0][0] * 1.3   # jarak antar baris yang paling umum
    keluar = []
    for i, (top, teks, dari_tabel) in enumerate(item):
        if batas and i > 0 and not dari_tabel and not item[i - 1][2] and top - item[i - 1][0] > batas:
            keluar.append("")
        keluar.append(teks)
    return "\n".join(keluar)


def baca_pdf(path, kode=None):
    import pdfplumber

    konfig = KONFIG_BACA.get(kode, {})
    halaman = []
    with pdfplumber.open(path) as pdf:
        for nomor, page in enumerate(pdf.pages):
            page = page.dedupe_chars(tolerance=1.5)  # huruf tercetak ganda ("CCCChhhh")
            if "crop" in konfig:
                x0, atas, x1, bawah = konfig["crop"]
                if nomor == 0 and konfig.get("awal_halaman1"):
                    for w in page.extract_words():
                        if w["text"] == konfig["awal_halaman1"]:
                            atas = max(atas, w["top"] - 1)
                            break
                page = page.crop((x0, atas, min(x1, page.width), min(bawah, page.height)))

            tabel = page.find_tables()
            if tabel:
                bbox = [t.bbox for t in tabel]

                def di_luar_tabel(obj, bbox=bbox):
                    if obj.get("object_type") != "char":
                        return True
                    cx = (obj["x0"] + obj["x1"]) / 2
                    cy = (obj["top"] + obj["bottom"]) / 2
                    return not any(a <= cx <= c and b <= cy <= d for a, b, c, d in bbox)

                teks = _item_teks(page.filter(di_luar_tabel), konfig)
                baris_tabel = _item_tabel(page, tabel)
            else:
                teks, baris_tabel = _item_teks(page, konfig), []
            halaman.append(_susun_halaman(teks, baris_tabel, konfig.get("paragraf", False)))
    return halaman

def _kunci_baris(baris):
    return re.sub(r"\d+", "#", baris.strip().lower())


def bersihkan_teks(halaman):
    baris_halaman = [[b.rstrip() for b in h.split("\n")] for h in halaman]

    jumlah = len(baris_halaman)
    berulang = set()
    if jumlah >= 3:
        hitung = {}
        for baris in baris_halaman:
            isi = [b for b in baris if b.strip()]
            kandidat = {_kunci_baris(b) for b in isi[:2] + isi[-2:]}
            for k in kandidat:
                hitung[k] = hitung.get(k, 0) + 1
        berulang = {k for k, n in hitung.items() if n / jumlah >= 0.5 and len(k) > 1}

    bersih = []
    for baris in baris_halaman:
        for b in baris:
            if b.strip() and (_kunci_baris(b) in berulang or POLA_NOMOR_HALAMAN.match(b)):
                continue
            bersih.append(b)
        bersih.append("")  # batas halaman

    teks = "\n".join(bersih)
    teks = teks.replace("", "")                                  
    teks = teks.replace(" ", " ").replace("\t", " ")
    teks = re.sub(r"([a-z])-\n([a-z])", r"\1\2", teks)                 
    teks = re.sub(r"[ ]{2,}", " ", teks)
    teks = re.sub(r" +\n", "\n", teks)
    teks = re.sub(r"\n{3,}", "\n\n", teks)
    return teks.strip()


def _rapikan_blok(teks):
    keluar, paragraf_baru, utuh_sebelumnya = [], True, False
    for baris in teks.split("\n"):
        baris = baris.strip()
        baris_utuh = baris.startswith(BARIS_UTUH)
        baris = baris.lstrip(PENANDA_BUTIR + BARIS_UTUH).strip()
        if not baris:
            paragraf_baru = True
            continue
        if (keluar and not paragraf_baru and not baris_utuh and not POLA_BARIS_BUTIR.match(baris)
                and " | " not in baris and " | " not in keluar[-1] and not utuh_sebelumnya):
            keluar[-1] += " " + baris
        else:
            keluar.append(baris)
        paragraf_baru = False
        utuh_sebelumnya = baris_utuh
    return "\n".join(keluar)


def _pecah_per_pola(teks, pola):
    blok, sekarang = [], []
    for baris in teks.split("\n"):
        if pola.match(baris) and sekarang:
            blok.append("\n".join(sekarang))
            sekarang = []
        sekarang.append(baris)
    if sekarang:
        blok.append("\n".join(sekarang))
    return [b.strip() for b in blok if b.strip()]


def _label(blok):
    baris = blok.split("\n")
    for b in baris[:3]:
        if POLA_TABEL_ANNEX.match(b):
            return b.split("|")[0].strip()
    cocok = re.match(r"^(\d+(?:\.\d+)*[a-z]?)\b", baris[0])
    return cocok.group(1) if cocok else baris[0][:50].rstrip()


def _pecah_panjang(blok, maks):
    if len(blok) <= maks:
        return [blok]
    jumlah = -(-len(blok) // maks)                 # pembulatan ke atas
    batas = min(maks, len(blok) / jumlah * 1.15)

    unit = []
    for baris in blok.split("\n"):
        if len(baris) > batas:
            unit.extend(k for k in re.split(r"(?<=[.!?;:])\s+", baris) if k)
        else:
            unit.append(baris)

    bagian, sekarang, terakhir = [], [], _label(blok)
    for u in unit:
        nomor = re.match(r"^(\d+(?:\.\d+)+[a-z]?)\b", u)
        if sekarang and sum(len(x) + 1 for x in sekarang) + len(u) > batas:
            bagian.append("\n".join(sekarang))
            sekarang = [f"(lanjutan {terakhir})"]
        if nomor:
            terakhir = nomor.group(1)
        sekarang.append(u)
    if sekarang:
        bagian.append("\n".join(sekarang))
    if len(bagian) > 1 and len(bagian[-1]) < 200 and len(bagian[-2]) + len(bagian[-1]) <= maks * 1.2:
        ekor = bagian.pop().split("\n", 1)[1]
        bagian[-1] += "\n" + ekor
    return bagian


def _mandiri(blok):
    return blok.startswith("Annex") or bool(POLA_TABEL_ANNEX.match(blok))


def _judul_ke_depan(blok):
    hasil, tunda = [], ""
    for i, b in enumerate(blok):
        if tunda:
            b = tunda + "\n" + b
            tunda = ""
        judul = len(b) <= 200 and all(POLA_JUDUL_S1.match(x) for x in b.split("\n"))
        judul_annex = b.startswith("Annex") and len(b) <= 400
        ada_depan = i + 1 < len(blok)
        if ada_depan and (judul or judul_annex):
            depan_annex = _mandiri(blok[i + 1])
            if (judul_annex and depan_annex) or (judul and not depan_annex):
                tunda = b
                continue
        hasil.append(b)
    if tunda:
        hasil.append(tunda)
    return hasil


def _banyak_angka(blok):
    digit = sum(ch.isdigit() for ch in blok) / max(len(blok), 1)
    return digit > 0.15 or blok.count(" | ") >= 3


def _gabung_blok_kecil(blok, maks, minimum):
    hasil = []
    for b in blok:
        if hasil and not _mandiri(b) and not _mandiri(hasil[-1]) and len(hasil[-1]) + len(b) + 1 <= maks:
            sebelum_kecil = len(hasil[-1]) < minimum
            sesudah_kecil = len(b) < minimum
            if (sebelum_kecil and not _banyak_angka(b)) or (
                    sesudah_kecil and not _banyak_angka(hasil[-1])):
                hasil[-1] += "\n" + b
                continue
        hasil.append(b)
    return hasil


def _chunk_berbasis_pola(teks, pola, maks=MAKS_CHAR, minimum=MIN_CHAR, gabung=True,
                         buang_pembuka=False, judul_depan=False):
    blok = _pecah_per_pola(teks, pola)
    if buang_pembuka and blok and not pola.match(blok[0].split("\n", 1)[0]):
        blok = blok[1:]
    blok = [_rapikan_blok(b) for b in blok]
    if judul_depan:
        blok = _judul_ke_depan(blok)
    if gabung:
        blok = _gabung_blok_kecil(blok, maks, minimum)
    hasil = []
    for b in blok:
        if POLA_TABEL_ANNEX.match(b.split("\n", 1)[-1] if b.startswith("Annex") else b):
            b = "Annex (tabel persyaratan norma per jumlah babak)\n" + b
        hasil.extend(_pecah_panjang(b, MAKS_ANNEX if _mandiri(b) else maks))
    return hasil

def chunk_regulasi(teks):
    return _chunk_berbasis_pola(teks, POLA_BUTIR_S1, buang_pembuka=True, judul_depan=True)


def chunk_house_rules(teks):
    return _chunk_berbasis_pola(teks, POLA_BUTIR_S2, gabung=False)


def chunk_daftar_aturan(teks):
    aturan = []
    for baris in teks.split("\n"):
        sel = [x.strip() for x in re.split(r"\s*\|\s*", baris.strip())]
        if len(sel) >= 3 and re.fullmatch(r"R\d+", sel[0]):
            aturan.append({"id": sel[0], "aturan": sel[1], "sumber": sel[2]})
        elif aturan and baris.strip() and sel[0] != "ID":
            aturan[-1]["aturan"] += " " + " ".join(s for s in sel if s)
    return [f"{a['id']}: {a['aturan']} (sumber: {a['sumber']})" for a in aturan]


STRATEGI = {
    "S1": chunk_regulasi,
    "S2": chunk_house_rules,
    "S3": chunk_daftar_aturan,
}

def bangun_chunk(path_sumber):
    """
    Baca seluruh dokumen di folder data/sumber, lalu pecah menjadi chunk.

    Keluaran berupa list of dict dengan kolom berikut.
        id      ID chunk berformat kode sumber dan nomor chunk, misalnya "S1_c03"
        sumber  kode sumber, misalnya "S1", diambil dari awal nama berkas
        teks    isi chunk

    Strategi pembacaan berkas dan pemecahan chunk ditentukan oleh kelompok.
    """
    chunks = []
    for pdf in sorted(path_sumber.glob("*.pdf")):
        cocok = re.match(r"^(S\d+)_", pdf.name)
        if not cocok:
            print(f"Lewati {pdf.name}: nama berkas tidak diawali kode sumber (S1_, S2_, ...)", file=sys.stderr)
            continue
        kode = cocok.group(1)

        teks = bersihkan_teks(baca_pdf(pdf, kode))
        pecah = STRATEGI.get(kode, chunk_regulasi)
        potongan = [p.strip() for p in pecah(teks) if p.strip()]

        for nomor, isi in enumerate(potongan, start=1):
            chunks.append({"id": f"{kode}_c{nomor:02d}", "sumber": kode, "teks": isi})
        print(f"{pdf.name}: {len(potongan)} chunk", file=sys.stderr)
    return chunks


def simpan_chunk(chunks, path=config.PATH_CHUNKS):
    validasi_chunk(chunks)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")


def muat_chunk(path=config.PATH_CHUNKS):
    if not path.exists():
        raise FileNotFoundError(f"{path} belum ada. Jalankan 'python src/korpus.py' terlebih dahulu.")
    with open(path, encoding="utf-8") as f:
        chunks = [json.loads(baris) for baris in f if baris.strip()]
    validasi_chunk(chunks)
    return chunks


def validasi_chunk(chunks):
    ids = set()
    for i, chunk in enumerate(chunks):
        for kolom in ("id", "sumber", "teks"):
            if kolom not in chunk:
                raise ValueError(f"Chunk ke-{i} tidak memiliki kolom '{kolom}'")
        if not POLA_ID_CHUNK.match(chunk["id"]):
            raise ValueError(f"ID chunk '{chunk['id']}' tidak sesuai format, contoh yang benar S1_c03")
        if not chunk["id"].startswith(chunk["sumber"] + "_"):
            raise ValueError(f"ID chunk '{chunk['id']}' tidak sesuai dengan sumber '{chunk['sumber']}'")
        if chunk["id"] in ids:
            raise ValueError(f"ID chunk '{chunk['id']}' muncul lebih dari sekali")
        ids.add(chunk["id"])


if __name__ == "__main__":
    chunks = bangun_chunk(config.PATH_SUMBER)
    simpan_chunk(chunks)
    print(f"{len(chunks)} chunk disimpan ke {config.PATH_CHUNKS}", file=sys.stderr)