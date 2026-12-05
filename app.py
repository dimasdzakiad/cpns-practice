import streamlit as st

from modules.loader import ambil_acak, hitung_soal

st.set_page_config(page_title="Latihan CPNS", page_icon="📘", layout="centered")

KATEGORI = {
    "TWK": {"nama": "Tes Wawasan Kebangsaan", "ikon": "🇮🇩"},
    "TIU": {"nama": "Tes Intelegensia Umum", "ikon": "🧠"},
    "TKP": {"nama": "Tes Karakteristik Pribadi", "ikon": "🤝"},
}


# ---------- Callback (dijalankan sebelum halaman digambar ulang) ----------
def pindah(nomor: int):
    st.session_state.sesi["index"] = nomor


def simpan_jawaban(id_soal: str):
    """Simpan pilihan radio ke dalam sesi supaya tidak hilang saat pindah soal."""
    st.session_state.sesi["jawaban"][id_soal] = st.session_state[f"radio_{id_soal}"]


def selesaikan():
    st.session_state.sesi["selesai"] = True


def keluar_sesi():
    st.session_state.sesi = None


# ---------- Halaman beranda ----------
def halaman_beranda():
    st.title("📘 Latihan CPNS Harian")
    st.write("Pilih materi, jumlah soal, dan mode latihan.")

    kode = st.radio(
        "Materi",
        list(KATEGORI.keys()),
        format_func=lambda k: f"{KATEGORI[k]['ikon']} {k} - {KATEGORI[k]['nama']}",
    )

    tersedia = hitung_soal(kode)
    if tersedia == 0:
        st.info(f"Bank soal {kode} belum tersedia. Segera hadir.")
    else:
        st.caption(f"Tersedia {tersedia} soal.")

    jumlah = st.selectbox("Jumlah soal", [5, 10, 20, 30, 50])
    mode = st.radio("Mode", ["Tanpa waktu", "Dengan waktu"], horizontal=True)

    menit = None
    if mode == "Dengan waktu":
        menit = st.slider("Batas waktu (menit)", min_value=5, max_value=60, value=15, step=5)

    if st.button("Mulai", type="primary", disabled=(tersedia == 0)):
        st.session_state.sesi = {
            "kategori": kode,
            "mode": mode,
            "menit": menit,
            "soal": ambil_acak(kode, jumlah),
            "jawaban": {},      # {id_soal: "B"}
            "index": 0,         # nomor soal yang sedang tampil
            "selesai": False,
        }
        st.rerun()


# ---------- Halaman sesi ----------
def halaman_sesi():
    sesi = st.session_state.sesi
    daftar = sesi["soal"]
    total = len(daftar)
    i = sesi["index"]
    soal = daftar[i]
    jawaban = sesi["jawaban"]
    terjawab = len(jawaban)

    st.title(f"Sesi {sesi['kategori']}")
    st.progress(terjawab / total, text=f"Terjawab {terjawab} dari {total}")

    # Soal
    st.subheader(f"Soal {i + 1} dari {total}")
    st.caption(soal["subtopik"])
    st.write(soal["pertanyaan"])

    pilihan = list(soal["opsi"].keys())
    tersimpan = jawaban.get(soal["id"])
    st.radio(
        "Pilih jawaban",
        pilihan,
        index=pilihan.index(tersimpan) if tersimpan else None,
        format_func=lambda k: f"{k}. {soal['opsi'][k]}",
        key=f"radio_{soal['id']}",
        on_change=simpan_jawaban,
        args=(soal["id"],),
        label_visibility="collapsed",
    )

    # Tombol sebelumnya / berikutnya
    kiri, kanan = st.columns(2)
    kiri.button("⬅️ Sebelumnya", on_click=pindah, args=(i - 1,),
                disabled=(i == 0), use_container_width=True)
    kanan.button("Berikutnya ➡️", on_click=pindah, args=(i + 1,),
                 disabled=(i == total - 1), use_container_width=True)

    # Navigasi nomor soal
    st.divider()
    st.caption("Navigasi soal (✅ = sudah dijawab)")
    for awal in range(0, total, 5):
        kolom = st.columns(5)
        for j, k in enumerate(kolom):
            n = awal + j
            if n < total:
                tanda = "✅ " if daftar[n]["id"] in jawaban else ""
                k.button(
                    f"{tanda}{n + 1}",
                    key=f"nav_{n}",
                    on_click=pindah,
                    args=(n,),
                    type="primary" if n == i else "secondary",
                    use_container_width=True,
                )

    # Selesai hanya aktif jika semua soal terjawab
    st.divider()
    st.button(
        "Selesai",
        type="primary",
        on_click=selesaikan,
        disabled=(terjawab < total),
        use_container_width=True,
    )
    if terjawab < total:
        st.caption(f"Jawab {total - terjawab} soal lagi untuk membuka tombol Selesai.")


def halaman_selesai():
    sesi = st.session_state.sesi
    st.title("🎉 Sesi selesai")
    st.success(f"Kamu menjawab {len(sesi['jawaban'])} dari {len(sesi['soal'])} soal.")
    st.info("Penilaian dan pembahasan kita buat di Tahap 4 dan 5.")
    st.button("Kembali ke beranda", on_click=keluar_sesi)


# ---------- Router sederhana ----------
if "sesi" not in st.session_state:
    st.session_state.sesi = None

if st.session_state.sesi is None:
    halaman_beranda()
elif st.session_state.sesi["selesai"]:
    halaman_selesai()
else:
    halaman_sesi()