import config
import llm
import retrieval
import json

def ambil_chunk(pertanyaan, chunks, k=config.JUMLAH_CHUNK):
    """
    Pilih chunk yang paling relevan dengan pertanyaan.

    Masukan
        pertanyaan  teks pertanyaan pengguna
        chunks      list chunk yang boleh diambil. Chunk yang dikecualikan
                    dengan opsi --kecualikan sudah dibuang sebelum fungsi ini dipanggil
        k           jumlah chunk yang diambil

    Keluaran berupa list chunk terurut dari yang paling relevan.
    Metode retrieval ditentukan oleh kelompok.
    """
    return retrieval.cari_chunk(pertanyaan, chunks, k)

def buat_jawaban(pertanyaan, chunk_terambil):
    """
    Hasilkan jawaban dan explanation dari chunk yang terambil.

    Keluaran berupa dict dengan kolom berikut.
        jawaban             teks jawaban, atau alasan penolakan jika abstain
        abstain             True jika bukti di chunk tidak cukup
        sitasi              list ID chunk yang mendukung jawaban
        langkah_penalaran   list dict berisi "klaim", "sitasi", dan "aturan"

    Prompt dan cara memastikan sitasi serta ID aturan valid ditentukan oleh kelompok.
    """
    if not chunk_terambil:
        return {
            "jawaban": "Tidak ada bukti yang tersedia", 
            "abstain": True, 
            "sitasi": [], 
            "langkah_penalaran": [],
        }
    
    konteks = "\n\n".join(f"[{c['id']}]\n{c['teks']}" for c in chunk_terambil)
    respons_teks = llm.chat(
        '''
        Jawab hanya dari konteks yang diberikan. 
        Keluaran berupa json dengan kolom berikut.
        jawaban             teks jawaban, atau alasan penolakan jika abstain
        abstain             True jika bukti di chunk tidak cukup
        sitasi              list ID chunk yang mendukung jawaban
        langkah_penalaran   list dict berisi "klaim", "sitasi", dan "aturan"
        ''', 
        
        f'''
        Konteks: {konteks}.
        Jawab pertanyaan berikut: {pertanyaan}
        '''
        , format_json=True)

    try:
        data = json.loads(respons_teks)
    except json.JSONDecodeError:
        return {
            "jawaban": "Kesalahan pada parsing respons JSON", 
            "abstain": True, 
            "sitasi": [], 
            "langkah_penalaran": [],
        }
    
    return data # TODO: sanitasi output

def jawab_tanpa_retrieval(pertanyaan):
    return llm.chat(
        "Jawab pertanyaan berikut dengan singkat dan jelas dalam bahasa Indonesia.",
        pertanyaan,
    )
