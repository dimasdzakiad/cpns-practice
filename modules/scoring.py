# Skor TWK dan TIU: benar = 5, salah/kosong = 0.
# TKP berbeda: tiap opsi punya skor 1-5 sendiri (kita pakai nanti).
SKOR_BENAR = 5

# Contoh nilai ambang. Passing grade bisa berubah tiap tahun,
# jadi cek pengumuman resmi BKN/panitia lalu sesuaikan angka ini.
AMBANG = {"TWK": 65, "TIU": 80, "TKP": 156}


def nilai_soal(kategori: str, soal: dict, jawaban: str | None) -> int:
    """Hitung skor satu soal."""
    if jawaban is None:
        return 0
    if kategori == "TKP":
        return soal["skor"].get(jawaban, 0)
    return SKOR_BENAR if jawaban == soal["kunci"] else 0


def hitung_hasil(sesi: dict) -> dict:
    """Ubah data sesi menjadi ringkasan hasil lengkap."""
    kategori = sesi["kategori"]
    detail = []
    per_subtopik = {}
    total_skor = 0

    for nomor, soal in enumerate(sesi["soal"], start=1):
        jawaban = sesi["jawaban"].get(soal["id"])
        skor = nilai_soal(kategori, soal, jawaban)
        benar = jawaban is not None and jawaban == soal.get("kunci")
        total_skor += skor

        detail.append({
            "nomor": nomor,
            "soal": soal,
            "jawaban": jawaban,
            "benar": benar,
            "skor": skor,
        })

        sub = per_subtopik.setdefault(soal["subtopik"], {"benar": 0, "total": 0})
        sub["total"] += 1
        sub["benar"] += 1 if benar else 0

    jumlah_benar = sum(1 for d in detail if d["benar"])
    kosong = sum(1 for d in detail if d["jawaban"] is None)
    return {
        "skor": total_skor,
        "benar": jumlah_benar,
        "salah": len(detail) - jumlah_benar - kosong,
        "kosong": kosong,
        "total": len(detail),
        "per_subtopik": per_subtopik,
        "detail": detail,
        "ambang": AMBANG.get(kategori),
    }