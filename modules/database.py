from datetime import datetime, timedelta, timezone

import psycopg
import streamlit as st
from psycopg.rows import dict_row

WIB = timezone(timedelta(hours=7))


def database_aktif() -> bool:
    try:
        return bool(st.secrets["db"]["url"])
    except Exception:
        return False


def _koneksi():
    # prepare_threshold=None: mematikan prepared statements supaya aman dipakai
    # lewat pooler Supabase (wajib untuk transaction mode, tidak merugikan di session mode).
    return psycopg.connect(
        st.secrets["db"]["url"],
        connect_timeout=15,
        prepare_threshold=None,
    )


def simpan_sesi(pengguna: str, sesi: dict, hasil: dict) -> bool:
    """Simpan ringkasan sesi dan detail jawaban. Return True kalau berhasil."""
    try:
        with _koneksi() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO hasil_sesi
                      (pengguna, kategori, mode, jumlah_soal, benar, salah, kosong, skor, durasi_detik)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (
                        pengguna, sesi["kategori"], sesi["mode"], hasil["total"],
                        hasil["benar"], hasil["salah"], hasil["kosong"],
                        hasil["skor"], int(sesi["durasi"]),
                    ),
                )
                sesi_id = cur.fetchone()[0]

                cur.executemany(
                    """
                    INSERT INTO jawaban_detail
                      (sesi_id, pengguna, kategori, id_soal, subtopik, jawaban, benar)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    [
                        (
                            sesi_id, pengguna, sesi["kategori"], d["soal"]["id"],
                            d["soal"]["subtopik"], d["jawaban"], d["benar"],
                        )
                        for d in hasil["detail"]
                    ],
                )
        return True  # blok `with` otomatis commit
    except Exception:
        return False


def ambil_riwayat(pengguna: str, limit: int = 100) -> list[dict]:
    """Sesi terbaru lebih dulu. Waktu sudah diubah ke WIB."""
    with _koneksi() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT kategori, mode, jumlah_soal, benar, salah, kosong, skor,
                       durasi_detik, waktu
                FROM hasil_sesi
                WHERE pengguna = %s
                ORDER BY waktu DESC
                LIMIT %s
                """,
                (pengguna, limit),
            )
            baris = cur.fetchall()
    for b in baris:
        b["waktu"] = b["waktu"].astimezone(WIB)
    return baris


def ambil_statistik_subtopik(pengguna: str) -> list[dict]:
    with _koneksi() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT kategori, subtopik,
                       COUNT(*) AS total,
                       SUM(CASE WHEN benar THEN 1 ELSE 0 END) AS benar
                FROM jawaban_detail
                WHERE pengguna = %s
                GROUP BY kategori, subtopik
                ORDER BY kategori, subtopik
                """,
                (pengguna,),
            )
            baris = cur.fetchall()
    for b in baris:
        b["total"] = int(b["total"])
        b["benar"] = int(b["benar"])
    return baris


def hitung_streak(riwayat: list[dict]) -> int:
    """Jumlah hari berturut-turut berlatih (hari ini atau kemarin sebagai titik awal)."""
    hari = {r["waktu"].date() for r in riwayat}
    if not hari:
        return 0
    sekarang = datetime.now(WIB).date()
    cek = sekarang if sekarang in hari else sekarang - timedelta(days=1)
    streak = 0
    while cek in hari:
        streak += 1
        cek -= timedelta(days=1)
    return streak