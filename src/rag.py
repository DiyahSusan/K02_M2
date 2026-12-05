import json
import re
import config
import llm
import retrieval

ATURAN_SAH = {f"R{i}" for i in range(1, 13)}

def ambil_chunk(pertanyaan, chunks, k=config.JUMLAH_CHUNK):
    """
    Pilih chunk yang paling relevan dengan pertanyaan.
    """
    return retrieval.cari_chunk(pertanyaan, chunks, k)

def buat_jawaban(pertanyaan, chunk_terambil):
    """
    Hasilkan jawaban dan explanation dari chunk yang terambil.
    """
    if not chunk_terambil:
        return {
            "jawaban": "Bukti pada konteks tidak mencukupi untuk menjawab pertanyaan.",
            "abstain": True,
            "sitasi": [],
            "langkah_penalaran": [],
        }

    id_chunk_sah = [c["id"] for c in chunk_terambil]
    set_id_chunk_sah = set(id_chunk_sah)
    konteks = "\n\n".join(f"[{c['id']}]\n{c['teks']}" for c in chunk_terambil)

    system_prompt = f"""Anda adalah asisten verifikasi domain catur FIDE. Jawab pertanyaan HANYA berdasarkan konteks yang diberikan.

Instruksi Penting:
1. Jika informasi atau bukti di konteks tidak cukup, tidak ada, atau pertanyaan berada di luar konteks, set "abstain" ke true dan jelaskan pada "jawaban".
2. Nilai "abstain" WAJIB berupa boolean asli (true atau false, bukan string).
3. "sitasi" HANYA boleh berisi ID chunk yang benar-benar ada pada daftar berikut: {id_chunk_sah}. Dilarang mengarang ID chunk.
4. "aturan" pada langkah penalaran HANYA boleh berisi kode ID aturan resmi: {sorted(list(ATURAN_SAH))}. Jika aturan tidak relevan atau tidak disebutkan di konteks, isi dengan null. Dilarang menulis deskripsi teks panjang pada field aturan.
5. Keluaran WAJIB berupa JSON valid dengan skema berikut tanpa teks tambahan di luar JSON:

Contoh format keluaran jika bukti ada:
{{
  "jawaban": "Pemain A memenuhi syarat karena memiliki 27 partai dan rating 2520.",
  "abstain": false,
  "sitasi": ["{id_chunk_sah[0]}"],
  "langkah_penalaran": [
    {{
      "klaim": "Pemain A mengumpulkan 27 partai norma.",
      "sitasi": ["{id_chunk_sah[0]}"],
      "aturan": "R3"
    }}
  ]
}}

Contoh format keluaran jika bukti tidak cukup:
{{
  "jawaban": "Konteks tidak memuat informasi mengenai hal tersebut.",
  "abstain": true,
  "sitasi": [],
  "langkah_penalaran": []
}}"""

    user_prompt = f"""Konteks:
{konteks}

Pertanyaan:
{pertanyaan}"""

    respons_teks = llm.chat(system_prompt, user_prompt, format_json=True)

    try:
        data = json.loads(respons_teks)
        if not isinstance(data, dict):
            raise ValueError("Keluaran bukan objek JSON dict.")
    except (json.JSONDecodeError, ValueError):
        return {
            "jawaban": "Kesalahan pada parsing respons JSON dari model.",
            "abstain": True,
            "sitasi": [],
            "langkah_penalaran": [],
        }

    return _sanitasi_keluaran(data, set_id_chunk_sah)

def _sanitasi_keluaran(data, set_id_chunk_sah):
    """
    Validasi defensif (jaring pengaman) untuk memastikan struktur,
    sitasi, dan ID aturan memenuhi kontrak validator.
    """
    # 1. Validasi boolean abstain
    abstain_raw = data.get("abstain", False)
    if isinstance(abstain_raw, bool):
        abstain = abstain_raw
    elif isinstance(abstain_raw, str):
        abstain = abstain_raw.strip().lower() == "true"
    else:
        abstain = bool(abstain_raw)

    jawaban = str(data.get("jawaban", "")).strip()

    # 2. Filter sitasi utama (hanya simpan ID yang ada di chunk_terambil, jaga keunikan)
    sitasi_mentah = data.get("sitasi", [])
    if not isinstance(sitasi_mentah, list):
        sitasi_mentah = []
    
    sitasi_bersih = []
    for c_id in sitasi_mentah:
        if isinstance(c_id, str) and c_id in set_id_chunk_sah and c_id not in sitasi_bersih:
            sitasi_bersih.append(c_id)

    # 3. Validasi langkah_penalaran
    langkah_mentah = data.get("langkah_penalaran", [])
    if not isinstance(langkah_mentah, list):
        langkah_mentah = []

    langkah_bersih = []
    for item in langkah_mentah:
        if not isinstance(item, dict):
            continue

        klaim = str(item.get("klaim", "")).strip()

        # Filter sitasi per langkah
        step_sitasi_mentah = item.get("sitasi", [])
        if not isinstance(step_sitasi_mentah, list):
            step_sitasi_mentah = []
        
        step_sitasi_bersih = []
        for s_id in step_sitasi_mentah:
            if isinstance(s_id, str) and s_id in set_id_chunk_sah and s_id not in step_sitasi_bersih:
                step_sitasi_bersih.append(s_id)
                # 4. Pastikan sitasi per langkah juga tercatat di sitasi utama
                if s_id not in sitasi_bersih:
                    sitasi_bersih.append(s_id)

        # Normalisasi ID aturan dengan regex R1-R12
        aturan_val = item.get("aturan")
        aturan_bersih = None
        if aturan_val is not None:
            match = re.search(r"\bR(?:[1-9]|1[0-2])\b", str(aturan_val).upper())
            if match and match.group(0) in ATURAN_SAH:
                aturan_bersih = match.group(0)

        langkah_bersih.append({
            "klaim": klaim,
            "sitasi": step_sitasi_bersih,
            "aturan": aturan_bersih,
        })

    # 5. Penanganan kasus non-abstain tanpa sitasi valid
    if not abstain and not sitasi_bersih:
        abstain = True
        jawaban = "Konteks terambil tidak memuat sitasi bukti yang valid untuk mendukung klaim."

    return {
        "jawaban": jawaban,
        "abstain": abstain,
        "sitasi": sitasi_bersih,
        "langkah_penalaran": langkah_bersih,
    }

def jawab_tanpa_retrieval(pertanyaan):
    return llm.chat(
        "Jawab pertanyaan berikut dengan singkat dan jelas dalam bahasa Indonesia.",
        pertanyaan,
    )