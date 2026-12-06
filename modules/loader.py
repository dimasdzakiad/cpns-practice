import json
import random
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"


def muat_soal(kategori: str) -> list[dict]:
    path = DATA_DIR / f"{kategori.lower()}.json"
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def hitung_soal(kategori: str) -> int:
    return len(muat_soal(kategori))


def ambil_acak(kategori: str, jumlah: int, sudah_dikerjakan: set | None = None):
    """Soal yang belum pernah dikerjakan didahulukan. Return (daftar_soal, jumlah_soal_baru)."""
    semua = muat_soal(kategori)
    jumlah = min(jumlah, len(semua))
    sudah = sudah_dikerjakan or set()

    baru = [s for s in semua if s["id"] not in sudah]
    lama = [s for s in semua if s["id"] in sudah]
    random.shuffle(baru)
    random.shuffle(lama)

    pilih = baru[:jumlah]
    kurang = jumlah - len(pilih)
    if kurang > 0:
        pilih += lama[:kurang]
    random.shuffle(pilih)
    return pilih, min(len(baru), jumlah)


def ambil_berdasarkan_id(kategori: str, daftar_id: list[str], jumlah: int) -> list[dict]:
    peta = {s["id"]: s for s in muat_soal(kategori)}
    ada = [peta[i] for i in daftar_id if i in peta]
    random.shuffle(ada)
    return ada[:jumlah]