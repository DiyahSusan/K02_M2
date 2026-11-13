import re

POLA_ID_ATURAN = re.compile(r"^R\d+$")


def validasi_keluaran(keluaran, chunk_terambil):
    peringatan = []
    id_terambil = {c["id"] for c in chunk_terambil}

    for kolom, tipe in (("jawaban", str), ("abstain", bool), ("sitasi", list), ("langkah_penalaran", list)):
        if kolom not in keluaran:
            peringatan.append(f"Kolom '{kolom}' tidak ada")
        elif not isinstance(keluaran[kolom], tipe):
            peringatan.append(f"Kolom '{kolom}' harus bertipe {tipe.__name__}")
    if peringatan:
        return peringatan

    for id_chunk in keluaran["sitasi"]:
        if id_chunk not in id_terambil:
            peringatan.append(f"Sitasi '{id_chunk}' bukan chunk yang terambil")

    for i, langkah in enumerate(keluaran["langkah_penalaran"]):
        if not isinstance(langkah, dict) or "klaim" not in langkah:
            peringatan.append(f"Langkah penalaran ke-{i} tidak memiliki kolom 'klaim'")
            continue
        for id_chunk in langkah.get("sitasi", []):
            if id_chunk not in id_terambil:
                peringatan.append(f"Langkah ke-{i} mensitasi '{id_chunk}' yang bukan chunk terambil")
            elif id_chunk not in keluaran["sitasi"]:
                peringatan.append(f"Langkah ke-{i} mensitasi '{id_chunk}' yang tidak ada di kolom sitasi")
        aturan = langkah.get("aturan")
        if aturan and not POLA_ID_ATURAN.match(aturan):
            peringatan.append(f"Langkah ke-{i} memakai ID aturan '{aturan}' yang tidak sesuai format, contoh yang benar R7")

    if not keluaran["abstain"] and not keluaran["sitasi"]:
        peringatan.append("Jawaban tidak abstain tetapi tidak memiliki sitasi")

    return peringatan


def susun_keluaran(pertanyaan, hasil, chunk_terambil):
    return {
        "pertanyaan": pertanyaan,
        "jawaban": hasil.get("jawaban"),
        "abstain": hasil.get("abstain"),
        "sitasi": hasil.get("sitasi"),
        "langkah_penalaran": hasil.get("langkah_penalaran"),
        "chunk_terambil": [c["id"] for c in chunk_terambil],
    }
