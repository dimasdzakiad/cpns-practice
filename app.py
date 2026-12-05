import json
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="Latihan CPNS", page_icon="📘", layout="centered")

DATA_DIR = Path(__file__).parent / "data"

KATEGORI = {
    "TWK": {"nama": "Tes Wawasan Kebangsaan", "file": "twk.json", "ikon": "🇮🇩"},
    "TIU": {"nama": "Tes Intelegensia Umum", "file": "tiu.json", "ikon": "🧠"},
    "TKP": {"nama": "Tes Karakteristik Pribadi", "file": "tkp.json", "ikon": "🤝"},
}


def hitung_soal(nama_file: str) -> int:
    """Hitung jumlah soal di file JSON. Return 0 kalau file belum ada."""
    path = DATA_DIR / nama_file
    if not path.exists():
        return 0
    with open(path, encoding="utf-8") as f:
        return len(json.load(f))


def halaman_beranda():
    st.title("📘 Latihan CPNS Harian")
    st.write("Pilih materi, jumlah soal, dan mode latihan.")

    kode = st.radio(
        "Materi",
        list(KATEGORI.keys()),
        format_func=lambda k: f"{KATEGORI[k]['ikon']} {k} - {KATEGORI[k]['nama']}",
    )

    tersedia = hitung_soal(KATEGORI[kode]["file"])
    if tersedia == 0:
        st.info(f"Bank soal {kode} belum tersedia. Segera hadir.")
    else:
        st.caption(f"Tersedia {tersedia} soal.")

    jumlah = st.selectbox("Jumlah soal", [10, 20, 30, 50])
    mode = st.radio("Mode", ["Tanpa waktu", "Dengan waktu"], horizontal=True)

    menit = None
    if mode == "Dengan waktu":
        menit = st.slider("Batas waktu (menit)", min_value=5, max_value=60, value=15, step=5)

    if st.button("Mulai", type="primary", disabled=(tersedia == 0)):
        st.session_state.sesi = {
            "kategori": kode,
            "jumlah": min(jumlah, tersedia),
            "mode": mode,
            "menit": menit,
        }
        st.rerun()


def halaman_sesi():
    sesi = st.session_state.sesi
    st.title(f"Sesi {sesi['kategori']}")
    st.json(sesi)
    st.warning("Halaman soal akan kita buat di Tahap 3 dan 4.")

    if st.button("Kembali (sementara)"):
        st.session_state.sesi = None
        st.rerun()


# --- Router sederhana ---
if "sesi" not in st.session_state:
    st.session_state.sesi = None

if st.session_state.sesi is None:
    halaman_beranda()
else:
    halaman_sesi()