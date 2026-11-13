# Starter Kit Milestone 2 IF4070 Representasi Pengetahuan dan Penalaran

Kerangka sistem RAG dengan model Qwen yang dijalankan secara lokal melalui Ollama. Starter kit ini hanya menyediakan bagian teknis, yaitu koneksi ke model, antarmuka `ask.py`, validasi format keluaran, dan skrip evaluasi. Bagian yang dinilai, yaitu pembentukan chunk, retrieval, prompt, dan pembentukan explanation, dikerjakan oleh kelompok.

## Persiapan

### 1. Pasang Python dan Ollama

- Python 3.10 atau lebih baru
- Ollama, unduh di https://ollama.com/download (tersedia untuk Windows, macOS, dan Linux)

### 2. Unduh model
Jalankan 
```bash
ollama serve
```

Biarkan, lalu buka terminal baru dan jalankan
```bash
ollama pull qwen3:4b
ollama pull nomic-embed-text
```

`qwen3:4b` membutuhkan RAM sekitar 4 sampai 6 GB. Model lain boleh dipakai selama masih keluarga Qwen dengan ukuran maksimal 8B parameter, misalnya `qwen3:8b`. Ganti `MODEL_LLM` di `src/config.py` jika memakai model lain.

`nomic-embed-text` hanya contoh model embedding. Model embedding dan metode retrieval bebas dipilih.

### 3. Siapkan repositori kelompok

Jangan melakukan fork, karena fork dari repositori publik tidak dapat dibuat private. Gunakan langkah berikut.

```bash
git clone https://github.com/wigaandini/IF4070-RAG-Starter-Kit.git KXX_M2
cd KXX_M2
git remote remove origin
git remote add origin <URL repositori private kelompok>
git push -u origin main
```

Beri nama repositori `KXX_M2`, dengan XX adalah nomor kelompok, lalu tambahkan akun GitHub asisten `wigaandini` sebagai collaborator.

### 4. Install dependensi

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 5. Uji koneksi ke model

```bash
python src/llm.py
python src/ask.py "Apa itu ontologi?" --tanpa-retrieval
```

Jika kedua perintah di atas menghasilkan jawaban, starter kit sudah siap digunakan.

## Struktur

```
src/
  config.py            konfigurasi model, path, dan jumlah chunk
  llm.py               koneksi ke Ollama, fungsi chat() dan embed()
  korpus.py            pembentukan dan pemuatan chunks.jsonl        [diisi kelompok]
  rag.py               retrieval dan pembentukan jawaban            [diisi kelompok]
  format_keluaran.py   validasi format keluaran
  ask.py               antarmuka command line
  evaluasi.py          menjalankan seluruh pertanyaan evaluasi
data/
  sumber/              dokumen sumber dari Milestone 1
  chunks.jsonl         dihasilkan oleh src/korpus.py
eval/
  pertanyaan.json      pertanyaan evaluasi
  hasil_evaluasi.json  dihasilkan oleh src/evaluasi.py
doc/                   laporan
contoh/                contoh format chunks.jsonl
```

## Yang perlu diimplementasikan

| Berkas | Fungsi | Tugas |
| --- | --- | --- |
| `src/korpus.py` | `bangun_chunk` | Membaca dokumen di `data/sumber` dan memecahnya menjadi chunk berformat `S1_c03` |
| `src/rag.py` | `ambil_chunk` | Memilih chunk yang paling relevan dengan pertanyaan |
| `src/rag.py` | `buat_jawaban` | Menghasilkan jawaban, status abstain, sitasi, dan langkah penalaran |

Fungsi lain boleh ditambahkan atau diubah, tetapi perintah dan format keluaran `ask.py` tidak boleh diubah.

## Menjalankan

```bash
python src/korpus.py
python src/ask.py "pertanyaan"
python src/ask.py "pertanyaan" --tanpa-retrieval
python src/ask.py "pertanyaan" --kecualikan S1_c03 S3_c01
python src/evaluasi.py
```

`ask.py` mencetak keluaran JSON ke layar. Jika keluaran tidak sesuai format, misalnya sitasi merujuk chunk yang tidak terambil, peringatan akan ditampilkan.

Opsi `--kecualikan` membuang chunk yang disebutkan sebelum `ambil_chunk` dipanggil, sehingga chunk tersebut dijamin tidak terambil.

`evaluasi.py` menjalankan seluruh pertanyaan di `eval/pertanyaan.json` dengan dan tanpa retrieval, lalu menyimpan hasilnya ke `eval/hasil_evaluasi.json`. Kolom `benar_rag`, `benar_tanpa_retrieval`, dan `kategori_kesalahan` diisi secara manual oleh kelompok. Nilai yang sudah diisi tetap dipertahankan ketika `evaluasi.py` dijalankan ulang.

## Pengumpulan

Setelah seluruh komponen selesai, buat final release dengan tag versi final sebelum batas waktu pengumpulan.

```bash
git tag v1.0-final
git push origin v1.0-final
```

Setelah itu buat release dari tag tersebut melalui halaman Releases di GitHub. Asisten hanya menilai isi repositori pada tag final tersebut.

## Catatan

- Jangan memasukkan berkas model atau indeks vektor ke repositori.
- Jika Qwen menampilkan proses berpikir panjang sebelum menjawab, starter kit sudah mematikan mode tersebut melalui opsi `think`. Bagian `<think>` yang masih muncul juga dibuang secara otomatis.
- Untuk membaca PDF, kelompok dapat memakai pustaka seperti `pypdf`. Tambahkan pustaka tambahan ke `requirements.txt`.

## Identitas Kelompok

Isi bagian ini setelah melakukan clone.

| | |
| --- | --- |
| Nomor kelompok | |
| Anggota | |
| Model Qwen | |
| Model embedding | |
| Tautan video | |
