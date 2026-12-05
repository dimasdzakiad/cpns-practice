import time

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from modules.database import (
    ambil_riwayat,
    ambil_statistik_subtopik,
    database_aktif,
    hitung_streak,
    simpan_sesi,
)
from modules.loader import ambil_acak, hitung_soal
from modules.scoring import hitung_hasil

st.set_page_config(page_title="Latihan CPNS", page_icon="📘", layout="centered")

KATEGORI = {
    "TWK": {"nama": "Tes Wawasan Kebangsaan", "ikon": "🇮🇩"},
    "TIU": {"nama": "Tes Intelegensia Umum", "ikon": "🧠"},
    "TKP": {"nama": "Tes Karakteristik Pribadi", "ikon": "🤝"},
}

CSS_FOKUS = """
<style>
[data-testid="stHeader"],
[data-testid="stToolbar"],
[data-testid="stDecoration"],
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"],
footer { display: none !important; }
</style>
"""


# ---------- Peringatan saat menutup / refresh tab ----------
def pengaman_tab(aktif: bool):
    if aktif:
        js = """
        const p = window.parent;
        if (!p.__cpnsGuard) {
            p.__cpnsGuard = function (e) { e.preventDefault(); e.returnValue = ''; };
            p.addEventListener('beforeunload', p.__cpnsGuard);
        }
        """
    else:
        js = """
        const p = window.parent;
        if (p.__cpnsGuard) {
            p.removeEventListener('beforeunload', p.__cpnsGuard);
            p.__cpnsGuard = null;
        }
        """
    components.html(f"<script>{js}</script>", height=0)


# ---------- Callback ----------
def pindah(nomor: int):
    st.session_state.sesi["index"] = nomor


def simpan_jawaban(id_soal: str):
    st.session_state.sesi["jawaban"][id_soal] = st.session_state[f"radio_{id_soal}"]


def selesaikan(waktu_habis: bool = False):
    sesi = st.session_state.sesi
    durasi = time.time() - sesi["mulai"]
    if sesi["menit"]:
        durasi = min(durasi, sesi["menit"] * 60)
    sesi["durasi"] = durasi
    sesi["waktu_habis"] = waktu_habis
    sesi["selesai"] = True


def keluar_sesi():
    st.session_state.sesi = None


def coba_simpan_lagi():
    st.session_state.sesi["simpan"] = "belum"


def format_durasi(detik: float) -> str:
    menit, sisa = divmod(int(detik), 60)
    return f"{menit} mnt {sisa} dtk"


def bersihkan_nama(teks: str) -> str:
    return " ".join(teks.strip().lower().split())[:30]


# ---------- Timer ----------
@st.fragment(run_every=1)
def tampilkan_timer():
    sesi = st.session_state.sesi
    if sesi is None or sesi["selesai"]:
        return

    batas = sesi["menit"] * 60
    sisa = batas - (time.time() - sesi["mulai"])

    if sisa <= 0:
        selesaikan(waktu_habis=True)
        st.rerun()

    menit, detik = divmod(int(sisa), 60)
    teks = f"⏱️ Sisa waktu: {menit:02d}:{detik:02d}"
    if sisa <= 60:
        st.error(teks)
    else:
        st.info(teks)
    st.progress(max(sisa / batas, 0.0))


# ---------- Beranda: tab Latihan ----------
def form_latihan():
    st.write("Pilih materi, jumlah soal, dan mode latihan.")

    # Nama disimpan di st.session_state.nama supaya tidak hilang saat sesi berjalan.
    if "nama_input" not in st.session_state:
        st.session_state.nama_input = st.session_state.get("nama", "")
    st.text_input(
        "Nama panggilan (untuk menyimpan riwayat)",
        key="nama_input",
        max_chars=30,
        placeholder="Kosongkan untuk mode tamu",
        help="Cukup nama panggilan, tanpa password. Jangan pakai data pribadi.",
    )
    st.session_state.nama = bersihkan_nama(st.session_state.nama_input)

    if not database_aktif():
        st.caption("Database belum dikonfigurasi, riwayat tidak akan disimpan.")
    elif not st.session_state.nama:
        st.caption("Mode tamu: hasil tidak disimpan.")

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
        menit = st.slider("Batas waktu (menit)", min_value=1, max_value=60, value=15, step=1)

    fokus = st.checkbox(
        "Mode fokus (layar terkunci sampai sesi selesai)",
        value=True,
        help="Menyembunyikan menu dan memberi peringatan saat menutup tab.",
    )

    if st.button("Mulai", type="primary", disabled=(tersedia == 0)):
        st.session_state.sesi = {
            "kategori": kode,
            "mode": mode,
            "menit": menit,
            "fokus": fokus,
            "pengguna": st.session_state.nama,
            "soal": ambil_acak(kode, jumlah),
            "jawaban": {},
            "index": 0,
            "selesai": False,
            "waktu_habis": False,
            "mulai": time.time(),
            "durasi": 0,
            "simpan": "belum",  # belum | ok | gagal | tamu
        }
        st.rerun()


# ---------- Beranda: tab Riwayat ----------
def tab_riwayat():
    nama = st.session_state.get("nama", "")

    if not database_aktif():
        st.info("Database belum dikonfigurasi.")
        return
    if not nama:
        st.info("Isi nama panggilan di tab Latihan untuk melihat riwayatmu.")
        return

    try:
        riwayat = ambil_riwayat(nama, limit=100)
        stat = ambil_statistik_subtopik(nama)
    except Exception:
        st.error("Gagal terhubung ke database. Coba lagi beberapa saat.")
        return

    if not riwayat:
        st.info(f"Belum ada riwayat untuk **{nama}**. Selesaikan satu sesi dulu.")
        return

    rata = sum(r["benar"] / r["jumlah_soal"] for r in riwayat) / len(riwayat) * 100
    k1, k2, k3 = st.columns(3)
    k1.metric("Total sesi", len(riwayat))
    k2.metric("Rata-rata akurasi", f"{rata:.0f}%")
    k3.metric("🔥 Streak harian", f"{hitung_streak(riwayat)} hari")

    st.subheader("Akurasi tiap sesi (%)")
    urut = list(reversed(riwayat))  # lama -> baru
    st.line_chart({"Akurasi (%)": [round(r["benar"] / r["jumlah_soal"] * 100) for r in urut]})

    st.subheader("Akurasi per subtopik")
    if stat:
        df = pd.DataFrame(stat)
        df["Akurasi (%)"] = (df["benar"] / df["total"] * 100).round()
        df["Subtopik"] = df["kategori"] + " - " + df["subtopik"]
        st.bar_chart(df.set_index("Subtopik")[["Akurasi (%)"]])
        terlemah = df.sort_values("Akurasi (%)").iloc[0]
        st.warning(f"Paling lemah: **{terlemah['Subtopik']}** ({terlemah['Akurasi (%)']:.0f}%).")

    st.subheader("Sesi terakhir")
    st.dataframe(
        [
            {
                "Waktu": r["waktu"].strftime("%d-%m-%Y %H:%M"),
                "Materi": r["kategori"],
                "Soal": r["jumlah_soal"],
                "Benar": r["benar"],
                "Skor": r["skor"],
                "Durasi": format_durasi(r["durasi_detik"]),
            }
            for r in riwayat[:20]
        ],
        hide_index=True,
        use_container_width=True,
    )


def halaman_beranda():
    st.title("📘 Latihan CPNS Harian")
    tab1, tab2 = st.tabs(["✏️ Latihan", "📈 Riwayat"])
    with tab1:
        form_latihan()
    with tab2:
        tab_riwayat()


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

    if sesi["menit"]:
        tampilkan_timer()

    st.progress(terjawab / total, text=f"Terjawab {terjawab} dari {total}")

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

    kiri, kanan = st.columns(2)
    kiri.button("⬅️ Sebelumnya", on_click=pindah, args=(i - 1,),
                disabled=(i == 0), use_container_width=True)
    kanan.button("Berikutnya ➡️", on_click=pindah, args=(i + 1,),
                 disabled=(i == total - 1), use_container_width=True)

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


# ---------- Halaman hasil + pembahasan ----------
def halaman_selesai():
    sesi = st.session_state.sesi
    hasil = hitung_hasil(sesi)

    # Simpan ke database HANYA sekali per sesi (halaman ini dijalankan ulang tiap klik).
    if sesi["simpan"] == "belum":
        if sesi["pengguna"] and database_aktif():
            with st.spinner("Menyimpan hasil..."):
                ok = simpan_sesi(sesi["pengguna"], sesi, hasil)
            sesi["simpan"] = "ok" if ok else "gagal"
        else:
            sesi["simpan"] = "tamu"

    st.title("🎉 Hasil Latihan")

    if sesi["simpan"] == "ok":
        st.caption(f"✅ Hasil tersimpan untuk **{sesi['pengguna']}**.")
    elif sesi["simpan"] == "gagal":
        st.error("Hasil gagal disimpan ke database.")
        st.button("Coba simpan lagi", on_click=coba_simpan_lagi)
    else:
        st.caption("Mode tamu: hasil tidak disimpan.")

    if sesi["waktu_habis"]:
        st.warning("⏰ Waktu habis. Sesi diselesaikan otomatis, soal yang belum dijawab bernilai 0.")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Skor", hasil["skor"])
    k2.metric("Benar", hasil["benar"])
    k3.metric("Salah", hasil["salah"])
    k4.metric("Waktu", format_durasi(sesi["durasi"]))
    if hasil["kosong"]:
        st.caption(f"Tidak dijawab: {hasil['kosong']} soal.")

    if hasil["ambang"]:
        st.caption(
            f"Nilai ambang {sesi['kategori']} (contoh): {hasil['ambang']}. "
            "Skor sesi pendek tidak bisa dibandingkan langsung dengan ambang tes penuh."
        )

    st.subheader("📊 Rangkuman per subtopik")
    baris = []
    for nama, v in hasil["per_subtopik"].items():
        persen = round(v["benar"] / v["total"] * 100)
        baris.append({
            "Subtopik": nama,
            "Benar": f"{v['benar']} / {v['total']}",
            "Persentase": f"{persen}%",
            "_persen": persen,
        })
    baris.sort(key=lambda b: b["_persen"])

    terlemah = [b for b in baris if b["_persen"] < 100]
    if terlemah:
        st.warning(f"Perlu diperkuat: **{terlemah[0]['Subtopik']}** ({terlemah[0]['Persentase']}).")
    else:
        st.success("Semua subtopik benar. Mantap!")

    st.table([{k: v for k, v in b.items() if k != "_persen"} for b in baris])

    st.subheader("📝 Pembahasan")
    tampil = st.radio(
        "Tampilkan",
        ["Semua soal", "Hanya yang salah"],
        horizontal=True,
        label_visibility="collapsed",
    )

    for d in hasil["detail"]:
        if tampil == "Hanya yang salah" and d["benar"]:
            continue

        soal = d["soal"]
        ikon = "✅" if d["benar"] else ("⚪" if d["jawaban"] is None else "❌")
        with st.expander(f"{ikon} Soal {d['nomor']} - {soal['subtopik']}"):
            st.write(soal["pertanyaan"])

            if d["jawaban"] is None:
                st.warning("Kamu tidak menjawab soal ini.")

            for huruf, teks in soal["opsi"].items():
                teks_opsi = f"**{huruf}.** {teks}"
                if huruf == soal["kunci"]:
                    st.success(f"{teks_opsi}  ← kunci jawaban")
                elif huruf == d["jawaban"]:
                    st.error(f"{teks_opsi}  ← jawabanmu")
                else:
                    st.write(teks_opsi)

            st.info(f"**Pembahasan:** {soal['pembahasan']}")
            if soal.get("sumber"):
                st.caption(f"Sumber: {soal['sumber']}")

    if tampil == "Hanya yang salah" and hasil["benar"] == hasil["total"]:
        st.success("Tidak ada soal yang salah.")

    st.divider()
    st.button("Kembali ke beranda", on_click=keluar_sesi, type="primary")


# ---------- Router ----------
if "sesi" not in st.session_state:
    st.session_state.sesi = None

sesi = st.session_state.sesi

if sesi is None:
    pengaman_tab(False)
    halaman_beranda()
elif sesi["selesai"]:
    pengaman_tab(False)
    halaman_selesai()
else:
    if sesi["fokus"]:
        st.markdown(CSS_FOKUS, unsafe_allow_html=True)
        pengaman_tab(True)
    halaman_sesi()