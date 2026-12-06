from datetime import datetime, timedelta, timezone

import psycopg
import streamlit as st
from psycopg.rows import dict_row

WIB = timezone(timedelta(hours=7))
TTL = 120  # detik


def database_aktif() -> bool:
    try:
        return bool(st.secrets["db"]["url"])
    except Exception:
        return False


def _koneksi():
    return psycopg.connect(
        st.secrets["db"]["url"],
        connect_timeout=15,
        prepare_threshold=None,
    )


def simpan_sesi(pengguna: str, sesi: dict, hasil: dict) -> bool:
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
        st.cache_data.clear()
        return True
    except Exception:
        return False


@st.cache_data(ttl=TTL, show_spinner=False)
def ambil_riwayat(pengguna: str, limit: int = 50) -> list[dict]:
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


@st.cache_data(ttl=TTL, show_spinner=False)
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


@st.cache_data(ttl=TTL, show_spinner=False)
def ambil_aktivitas_harian(pengguna: str, hari: int = 365) -> list[dict]:
    with _koneksi() as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(
                """
                SELECT (waktu AT TIME ZONE 'Asia/Jakarta')::date AS hari,
                       COUNT(*) AS sesi,
                       SUM(jumlah_soal) AS soal,
                       SUM(benar) AS benar
                FROM hasil_sesi
                WHERE pengguna = %s AND waktu >= now() - make_interval(days => %s)
                GROUP BY 1
                ORDER BY 1
                """,
                (pengguna, hari),
            )
            baris = cur.fetchall()
    for b in baris:
        b["sesi"], b["soal"], b["benar"] = int(b["sesi"]), int(b["soal"]), int(b["benar"])
    return baris


@st.cache_data(ttl=TTL, show_spinner=False)
def ambil_id_dikerjakan(pengguna: str, kategori: str) -> list[str]:
    with _koneksi() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT DISTINCT id_soal FROM jawaban_detail WHERE pengguna = %s AND kategori = %s",
                (pengguna, kategori),
            )
            return [r[0] for r in cur.fetchall()]


@st.cache_data(ttl=TTL, show_spinner=False)
def ambil_id_salah(pengguna: str, kategori: str) -> list[str]:
    with _koneksi() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id_soal FROM (
                    SELECT DISTINCT ON (id_soal) id_soal, benar
                    FROM jawaban_detail
                    WHERE pengguna = %s AND kategori = %s
                    ORDER BY id_soal, id DESC
                ) t
                WHERE benar = false
                """,
                (pengguna, kategori),
            )
            return [r[0] for r in cur.fetchall()]


@st.cache_data(ttl=TTL, show_spinner=False)
def ambil_cakupan(pengguna: str) -> dict:
    with _koneksi() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT kategori, COUNT(DISTINCT id_soal)
                FROM jawaban_detail WHERE pengguna = %s GROUP BY kategori
                """,
                (pengguna,),
            )
            return {k: int(n) for k, n in cur.fetchall()}


def hitung_streak(aktivitas: list[dict]) -> int:
    hari = {a["hari"] for a in aktivitas}
    if not hari:
        return 0
    sekarang = datetime.now(WIB).date()
    cek = sekarang if sekarang in hari else sekarang - timedelta(days=1)
    streak = 0
    while cek in hari:
        streak += 1
        cek -= timedelta(days=1)
    return streak