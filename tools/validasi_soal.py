import json
import sys
from collections import Counter
from pathlib import Path

DATA = Path(__file__).parent.parent / "data"
HURUF = ["A", "B", "C", "D", "E"]
SUBTOPIK_TWK = {
    "Pancasila", "UUD 1945", "NKRI", "Bhinneka Tunggal Ika",
    "Sejarah", "Bahasa Indonesia", "Integritas Nasional", "Pilar Negara",
}


def cek_file(path: Path):
    error, peringatan = [], []
    kategori = path.stem.upper()

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"JSON rusak di baris {e.lineno}: {e.msg}"], [], Counter()

    id_terlihat, teks_terlihat, kunci = set(), set(), Counter()

    for n, s in enumerate(data, start=1):
        label = s.get("id", f"soal ke-{n}")

        for f in ("id", "subtopik", "pertanyaan", "opsi", "pembahasan"):
            if not s.get(f):
                error.append(f"{label}: field '{f}' kosong atau hilang")

        if s.get("id") in id_terlihat:
            error.append(f"{label}: id ganda")
        id_terlihat.add(s.get("id"))

        teks = " ".join(s.get("pertanyaan", "").lower().split())
        if teks in teks_terlihat:
            peringatan.append(f"{label}: pertanyaan ganda")
        teks_terlihat.add(teks)

        opsi = s.get("opsi", {})
        if list(opsi.keys()) != HURUF:
            error.append(f"{label}: opsi harus tepat A, B, C, D, E berurutan")
        if len(set(opsi.values())) < len(opsi):
            error.append(f"{label}: ada dua opsi dengan teks yang sama")

        if kategori == "TKP":
            if sorted(s.get("skor", {}).values()) != [1, 2, 3, 4, 5]:
                error.append(f"{label}: skor TKP harus berisi 1,2,3,4,5 masing-masing sekali")
        else:
            if s.get("kunci") not in opsi:
                error.append(f"{label}: kunci '{s.get('kunci')}' tidak ada di opsi")
            kunci[s.get("kunci")] += 1

        if kategori == "TWK" and s.get("subtopik") not in SUBTOPIK_TWK:
            peringatan.append(f"{label}: subtopik '{s.get('subtopik')}' tidak dikenal (salah ketik?)")
        if not s.get("sumber"):
            peringatan.append(f"{label}: belum ada field 'sumber'")

    return error, peringatan, kunci


def main():
    ada_error = False
    for nama in ("twk.json", "tiu.json", "tkp.json"):
        path = DATA / nama
        if not path.exists():
            continue
        error, peringatan, kunci = cek_file(path)
        print(f"\n=== {nama} ===")
        for e in error:
            print(f"  [ERROR]     {e}")
        for p in peringatan:
            print(f"  [PERINGATAN] {p}")
        if kunci:
            print(f"  Sebaran kunci: {dict(sorted(kunci.items()))}")
        if not error and not peringatan:
            print("  OK")
        ada_error = ada_error or bool(error)

    sys.exit(1 if ada_error else 0)


if __name__ == "__main__":
    main()