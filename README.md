# K02_M2 — Sistem RAG dan Explanation: Gelar Pemain Catur

Tugas Besar IF4070 Representasi Pengetahuan dan Penalaran, Milestone 2.

Sistem *retrieval-augmented generation* (RAG) berbasis model bahasa Qwen yang dijalankan secara lokal melalui Ollama. Sistem menjawab pertanyaan seputar aturan gelar pemain catur (FIDE Title Regulations ditambah *house rules* kelompok), menyertakan sitasi chunk sumber dan rantai penalaran yang merujuk ID aturan R1–R12, serta menolak menjawab (*abstain*) jika bukti di korpus tidak cukup.

Repositori ini dibangun dari [IF4070 RAG Starter Kit](https://github.com/wigaandini/IF4070-RAG-Starter-Kit).

## Identitas Kelompok

| | |
| --- | --- |
| Nomor kelompok | 02 |
| Domain | Gelar pemain catur (FIDE Title Regulations B.01 2024 + *house rules* kelompok) |
| Model Qwen | `qwen3:4b-instruct-2507-q4_K_M` (Qwen3-4B-Instruct-2507, 4 miliar parameter, kuantisasi Q4_K_M) |
| Model embedding | `bge-m3` (melalui Ollama) |
| Konfigurasi | `temperature = 0`, 5 chunk terambil per pertanyaan |
| Tautan video | [Link](https://drive.google.com/file/d/1skw30bl0gVGtgV17f4wktMdgN9FEqdME/view?usp=sharing) |

| NIM | Nama | Peran |
| --- | --- | --- |
| 13523041 | Hanif Kalyana Aditya | Evaluation & Experiment  |
| 13523080 | Diyah Susan Nugrahani | Corpus & Retrieval  |
| 13523135 | Ahmad Syafiq | Generation & Explanation |

**Catatan pemilihan model.** Tag `qwen3:4b` di Ollama saat ini menunjuk ke varian *thinking* (`qwen3:4b-thinking-2507`) yang selalu menjalankan proses berpikir sebelum menjawab dan tidak dapat dimatikan dengan opsi `think`. Karena itu kelompok memakai varian *instruct* (non-thinking) dengan ukuran yang sama. Seluruh eksperimen memakai model dan konfigurasi yang sama.

## Prasyarat

- Python 3.10 atau lebih baru (diuji dengan Python 3.12.16)
- [Ollama](https://ollama.com/download) (diuji dengan versi 0.40.19)
- SWI-Prolog, hanya untuk menjalankan ulang baseline Prolog (diuji dengan versi 11.0.1)

## Persiapan

### 1. Jalankan Ollama dan unduh model

```bash
ollama serve
```

Biarkan berjalan, lalu di terminal lain:

```bash
ollama pull qwen3:4b-instruct-2507-q4_K_M
ollama pull bge-m3
```

Di macOS dengan Homebrew, Ollama juga dapat dijalankan di latar belakang dengan `brew services start ollama`.

### 2. Pasang dependensi Python

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Pastikan `python3` yang dipakai minimal versi 3.10. Jika `python3` bawaan sistem lebih lama, gunakan misalnya `python3.12 -m venv .venv`.

### 3. Uji koneksi ke model

```bash
python src/llm.py
```

Kedua model harus berstatus `[OK]`.

## Korpus

Korpus terdiri atas seluruh dokumen sumber Milestone 1 di `data/sumber/`.

| Kode | Berkas | Isi | Jumlah chunk |
| --- | --- | --- | --- |
| S1 | `S1_FIDE_Title_Regulations_2024.pdf` | FIDE Title Regulations (Handbook B.01), berlaku 1 Januari 2024 | 43 |
| S2 | `S2_house_rules_kelompok.pdf` | *House rules* kelompok (fiktif) yang menggantikan pasal 0.4.4 FIDE | 3 |
| S3 | `S3_daftar_aturan.pdf` | Daftar aturan final R1–R12 | 12 |

Chunk disimpan di `data/chunks.jsonl` (satu chunk per baris, kolom `id`, `sumber`, `teks`) dengan ID berformat kode sumber dan nomor chunk, misalnya `S1_c03`. Berkas ini sudah tersedia di repositori. Untuk membangunnya ulang dari PDF:

```bash
python src/korpus.py
```

Korpus tidak memuat pertanyaan evaluasi maupun jawabannya.

## Menjalankan Sistem

```bash
python src/ask.py "pertanyaan"                              # RAG lengkap
python src/ask.py "pertanyaan" --tanpa-retrieval            # Qwen tanpa konteks korpus
python src/ask.py "pertanyaan" --kecualikan S1_c03 S3_c01   # RAG tanpa chunk tertentu (uji faithfulness)
```

Keluaran berupa JSON berisi `jawaban`, `abstain`, `sitasi`, `langkah_penalaran`, dan `chunk_terambil`. Peringatan format (misalnya sitasi yang bukan chunk terambil) dicetak ke *stderr*.

Retrieval menggabungkan BM25 dan kemiripan embedding `bge-m3` dengan *reciprocal rank fusion*. Pada pemanggilan pertama, embedding seluruh chunk dihitung lalu disimpan di `.cache/embedding_chunk.json`. Berkas cache ini tidak dimasukkan ke repositori dan akan dibuat ulang secara otomatis.

## Evaluasi dan Eksperimen

| Berkas | Isi |
| --- | --- |
| `eval/pertanyaan.json` | 26 pertanyaan evaluasi: 10 `cq`, 4 `parafrase`, 3 `twist`, 3 `tak_terjawab`, 6 `multi_sumber` |
| `eval/hasil_evaluasi.json` | Keluaran RAG dan Qwen tanpa retrieval untuk setiap pertanyaan, beserta penilaian manual kelompok |
| `eval/hasil_prolog.json` | Baseline basis pengetahuan Prolog Milestone 1 untuk pertanyaan `cq` dan `parafrase` |
| `eval/hasil_faithfulness.json` | Hasil uji faithfulness untuk 11 jawaban RAG yang benar dan bersitasi, beserta penilaian manual kelompok |

Seluruh eksperimen dijalankan pada commit `306bb64` (titik *freeze* kode, korpus, model, dan konfigurasi). Penilaian benar atau salah dilakukan secara manual oleh kelompok, bukan oleh model bahasa.

### Perbandingan RAG dan Qwen tanpa retrieval

```bash
python src/evaluasi.py
python src/evaluasi.py --hanya-baru   # hanya jalankan pertanyaan yang belum memiliki keluaran
```

Skrip menjalankan setiap pertanyaan di `eval/pertanyaan.json` dengan dan tanpa retrieval, lalu menyimpan hasilnya ke `eval/hasil_evaluasi.json`. Kolom `benar_rag`, `benar_tanpa_retrieval`, `kategori_kesalahan`, dan `catatan` diisi secara manual oleh kelompok dan tetap dipertahankan ketika skrip dijalankan ulang. Jika pemanggilan model gagal untuk suatu pertanyaan, galatnya dicatat di kolom `galat_rag` atau `galat_tanpa_retrieval` dan evaluasi berlanjut ke pertanyaan berikutnya.

Opsi `--hanya-baru` memakai ulang keluaran sistem yang sudah ada di `eval/hasil_evaluasi.json` dan hanya menjalankan pertanyaan baru. Pertanyaan Q23–Q26 ditambahkan setelah run pertama agar jumlah jawaban benar yang bersitasi mencukupi untuk uji faithfulness, lalu dijalankan dengan opsi ini pada commit yang sama.

### Uji faithfulness

```bash
python src/uji_faithfulness.py                  # tampilkan kandidat: jawaban RAG yang dinilai benar dan memiliki sitasi
python src/uji_faithfulness.py Q01 Q02 ...      # jalankan ulang dengan seluruh chunk yang disitasi dikecualikan
```

Skrip menjalankan ulang setiap pertanyaan terpilih dengan opsi yang setara dengan `python src/ask.py "..." --kecualikan <sitasi>`, lalu menyimpan jawaban awal, keluaran ulang, dan perintah `ask.py` yang setara ke `eval/hasil_faithfulness.json`. Kolom `sitasi_terbukti_dipakai` dan `catatan` diisi secara manual oleh kelompok. Kolom `jawaban_teks_berubah` hanya perbandingan teks otomatis sebagai bantuan, bukan penilaian.

### Baseline Prolog

Baseline memakai basis pengetahuan Prolog Milestone 1 Part 2 (`kb.pl`, `abox.pl`, `main.pl`) dari repositori [IF4070-Kelompok02-Korpus-Sistem-RAG](https://github.com/hnfadtya/IF4070-Kelompok02-Korpus-Sistem-RAG) pada commit `3458fa9`. Setiap pertanyaan `cq` dan `parafrase` diterjemahkan secara manual ke kueri `classify/2`. Kueri, hasil, dan kueri pendukungnya tercatat di `eval/hasil_prolog.json`. Untuk menjalankan ulang:

```bash
cd IF4070-Kelompok02-Korpus-Sistem-RAG
swipl src/main.pl
?- classify(player_a, gm_norm_qualified).
```

## Struktur Repositori

```
src/
  config.py            konfigurasi model, path, dan jumlah chunk
  llm.py               koneksi ke Ollama, fungsi chat() dan embed()
  korpus.py            pembacaan PDF dan pembentukan chunks.jsonl
  retrieval.py         retrieval hibrida BM25 + embedding
  rag.py               ambil_chunk dan buat_jawaban
  format_keluaran.py   validasi format keluaran
  ask.py               antarmuka command line
  evaluasi.py          menjalankan seluruh pertanyaan evaluasi
  uji_faithfulness.py  uji faithfulness dengan mengecualikan chunk yang disitasi
  uji_retrieval.py     uji recall retrieval
data/
  sumber/              dokumen sumber S1–S3
  chunks.jsonl         korpus hasil chunking
eval/                  pertanyaan dan hasil eksperimen
doc/                   laporan K02_M2_Laporan.pdf
```

## Catatan

- Berkas model dan indeks atau cache vektor tidak dimasukkan ke repositori. Sistem dapat dijalankan ulang dengan langkah di atas.
- Versi yang dinilai adalah tag rilis final `v1.0-final`.
