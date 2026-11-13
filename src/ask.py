import argparse
import json
import sys

import config
import korpus
import rag
from format_keluaran import susun_keluaran, validasi_keluaran
from llm import OllamaError


def jalankan(pertanyaan, tanpa_retrieval=False, kecualikan=None, chunks=None):
    if tanpa_retrieval:
        return {"pertanyaan": pertanyaan, "jawaban": rag.jawab_tanpa_retrieval(pertanyaan)}, []

    if chunks is None:
        chunks = korpus.muat_chunk()
    kecualikan = set(kecualikan or [])
    chunks_boleh = [c for c in chunks if c["id"] not in kecualikan]

    chunk_terambil = rag.ambil_chunk(pertanyaan, chunks_boleh, config.JUMLAH_CHUNK)
    bocor = [c["id"] for c in chunk_terambil if c["id"] in kecualikan]
    if bocor:
        raise RuntimeError(f"Chunk yang dikecualikan ikut terambil: {bocor}")

    hasil = rag.buat_jawaban(pertanyaan, chunk_terambil)
    keluaran = susun_keluaran(pertanyaan, hasil, chunk_terambil)
    return keluaran, validasi_keluaran(keluaran, chunk_terambil)


def main():
    parser = argparse.ArgumentParser(description="Sistem RAG IF4070")
    parser.add_argument("pertanyaan")
    parser.add_argument("--tanpa-retrieval", action="store_true")
    parser.add_argument("--kecualikan", nargs="*", default=[], metavar="ID_CHUNK")
    args = parser.parse_args()

    try:
        keluaran, peringatan = jalankan(args.pertanyaan, args.tanpa_retrieval, args.kecualikan)
    except (OllamaError, FileNotFoundError, NotImplementedError, ValueError) as e:
        print(f"[GAGAL] {e}", file=sys.stderr)
        sys.exit(1)

    print(json.dumps(keluaran, ensure_ascii=False, indent=2))
    for p in peringatan:
        print(f"[PERINGATAN] {p}", file=sys.stderr)


if __name__ == "__main__":
    main()
