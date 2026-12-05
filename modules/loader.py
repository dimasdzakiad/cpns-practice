import json
import random
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"


def muat_soal(kategori: str) -> list[dict]:
    """Baca semua soal dari file JSON. Contoh: muat_soal('TWK') membaca data/twk.json."""
    path = DATA_DIR / f"{kategori.lower()}.json"
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def hitung_soal(kategori: str) -> int:
    return len(muat_soal(kategori))


def ambil_acak(kategori: str, jumlah: int) -> list[dict]:
    """Ambil `jumlah` soal acak tanpa duplikat."""
    semua = muat_soal(kategori)
    jumlah = min(jumlah, len(semua))
    return random.sample(semua, jumlah)