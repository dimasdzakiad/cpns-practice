import time
from datetime import datetime

import streamlit as st

from modules import ui
from modules.browser import jalankan_js
from modules.database import (
    WIB,
    ambil_aktivitas_harian,
    ambil_cakupan,
    ambil_id_dikerjakan,
    ambil_id_salah,
    ambil_riwayat,
    ambil_statistik_subtopik,
    database_aktif,
    hitung_streak,
    uji_koneksi,
    simpan_sesi,
)
from modules.loader import ambil_acak, ambil_berdasarkan_id, hitung_soal
from modules.scoring import hitung_hasil

st.set_page_config(page_title="Latihan CPNS", page_icon="📘", layout="centered")

KATEGORI = {
    "TWK": {"nama": "Tes Wawasan Kebangsaan", "ikon": "🇮🇩"},
    "TIU": {"nama": "Tes Intelegensia Umum", "ikon": "🧠"},
    "TKP": {"nama": "Tes Karakteristik Pribadi", "ikon": "🤝"},
}
JENIS = {
    "baru": "🆕 Soal baru (belum pernah dikerjakan)",
    "acak": "🔀 Acak dari semua soal",
    "salah": "🔁 Ulang soal yang pernah salah",
}
# Tanpa login: semua data disimpan atas satu identitas tetap (dipakai bersama).
PENGGUNA = "pengguna-umum"
TARGET_HARIAN = 10

CSS_FOKUS = """
<style>
[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], footer
{ display: none !important; }
</style>
"""


# ---------- Peringatan saat menutup / refresh tab ----------
def pengaman_tab(aktif: bool):
    if aktif:
        jalankan_js("""
            if (!window.__cpnsGuard) {
                window.__cpnsGuard = function (e) { e.preventDefault(); e.returnValue = ''; };
                window.addEventListener('beforeunload', window.__cpnsGuard);
            }
        """)
    else:
        jalankan_js("""
            if (window.__cpnsGuard) {
                window.removeEventListener('beforeunload', window.__cpnsGuard);
                window.__cpnsGuard = null;
            }
        """)


# ---------- Sesi ----------
def buat_sesi(kode, soal, mode, menit, fokus, catatan=""):
    return {
        "uid": int(time.time() * 1000),
        "kategori": kode,
        "mode": mode,
        "menit": menit,
        "fokus": fokus,
        "pengguna": PENGGUNA,
        "soal": soal,
        "jawaban": {},
        "index": 0,
        "selesai": False,
        "waktu_habis": False,
        "mulai": time.time(),
        "durasi": 0,
        "simpan": "belum",  # belum | ok | gagal | tamu
        "catatan": catatan,
    }


def mulai_sesi(kode, jumlah, mode, menit, fokus, jenis):
    uid = PENGGUNA
    catatan = ""
    try:
        if jenis == "salah":
            soal = ambil_berdasarkan_id(kode, ambil_id_salah(uid, kode), jumlah)
            if not soal:
                st.warning("Belum ada soal salah yang perlu diulang.")
                return
        elif jenis == "baru":
            sudah = set(ambil_id_dikerjakan(uid, kode))
            soal, baru = ambil_acak(kode, jumlah, sudah)
            if baru < len(soal):
                catatan = (
                    f"Soal baru tersisa {baru}. Sisanya diambil dari soal "
                    "yang pernah kamu kerjakan."
                )
        else:
            soal, _ = ambil_acak(kode, jumlah)
    except Exception:
        st.error("Gagal membaca riwayat dari database. Coba lagi sebentar.")
        return

    st.session_state.sesi = buat_sesi(kode, soal, mode, menit, fokus, catatan)
    st.rerun()


def ulangi_salah(kode, soal, mode, menit, fokus):
    st.session_state.sesi = buat_sesi(kode, soal, mode, menit, fokus, "Mengulang soal yang salah.")


def pindah(nomor: int):
    st.session_state.sesi["index"] = nomor


def simpan_jawaban(id_soal: str):
    sesi = st.session_state.sesi
    sesi["jawaban"][id_soal] = st.session_state[f"radio_{sesi['uid']}_{id_soal}"]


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


def galat_db():
    """Tampilkan error database beserta penyebabnya."""
    st.error("Gagal terhubung ke database.")
    for status, pesan in uji_koneksi():
        (st.success if status == "ok" else st.error)(pesan)


# ---------- Bar atas ----------
def bar_atas():
    st.markdown(ui.brand(), unsafe_allow_html=True)


# ---------- Tab Dashboard ----------
def tab_dashboard():
    uid = PENGGUNA
    if not database_aktif():
        st.info("Database belum dikonfigurasi.")
        return

    try:
        aktivitas = ambil_aktivitas_harian(uid)
        stat = ambil_statistik_subtopik(uid)
        cakupan = ambil_cakupan(uid)
    except Exception:
        galat_db()
        return

    hari_ini = datetime.now(WIB).date()
    total_soal = sum(a["soal"] for a in aktivitas)
    total_benar = sum(a["benar"] for a in aktivitas)
    total_sesi = sum(a["sesi"] for a in aktivitas)
    akurasi = total_benar / total_soal * 100 if total_soal else 0
    streak = hitung_streak(aktivitas)
    soal_hari_ini = sum(a["soal"] for a in aktivitas if a["hari"] == hari_ini)

    st.markdown(
        ui.hero(
            "Halo, Pelajar 👋",
            "Konsisten sedikit tiap hari lebih ampuh daripada maraton semalam.",
            chip=f"🔥 {streak} hari beruntun",
        ),
        unsafe_allow_html=True,
    )

    st.markdown(
        ui.kpi_grid([
            ("📚", "rgba(129,140,248,.18)", total_soal, "Soal dikerjakan"),
            ("🎯", "rgba(52,211,153,.16)", f"{akurasi:.0f}%", "Akurasi"),
            ("🗂️", "rgba(251,191,36,.16)", total_sesi, "Sesi latihan"),
            ("🔥", "rgba(248,113,113,.16)", streak, "Streak (hari)"),
        ]),
        unsafe_allow_html=True,
    )

    kiri, kanan = st.columns(2)
    with kiri.container(border=True):
        st.markdown(ui.judul("Target hari ini"), unsafe_allow_html=True)
        st.markdown(
            ui.ring(soal_hari_ini / TARGET_HARIAN, f"{soal_hari_ini}/{TARGET_HARIAN}", "soal"),
            unsafe_allow_html=True,
        )
        if soal_hari_ini >= TARGET_HARIAN:
            st.success("Target tercapai!")

    with kanan.container(border=True):
        st.markdown(ui.judul("Mulai cepat", "TWK · 10 soal · tanpa waktu"), unsafe_allow_html=True)
        if st.button("🆕 Soal baru", key="cepat_baru", type="primary", width="stretch"):
            mulai_sesi("TWK", 10, "Tanpa waktu", None, True, "baru")
        if st.button("🔁 Ulang soal yang salah", key="cepat_salah", width="stretch"):
            mulai_sesi("TWK", 10, "Tanpa waktu", None, True, "salah")

    with st.container(border=True):
        aktif = sum(1 for a in aktivitas if a["soal"] > 0)
        st.markdown(ui.judul("Aktivitas belajar", f"{aktif} hari aktif dalam 1 tahun terakhir"),
                    unsafe_allow_html=True)
        per_hari = {a["hari"]: a["soal"] for a in aktivitas}
        st.markdown(ui.heatmap(per_hari, hari_ini), unsafe_allow_html=True)

    if stat:
        with st.container(border=True):
            st.markdown(ui.judul("Akurasi per subtopik", "Diurutkan dari yang terlemah"),
                        unsafe_allow_html=True)
            baris = [
                {"nama": f"{s['kategori']} · {s['subtopik']}", "benar": s["benar"], "total": s["total"]}
                for s in stat
            ]
            st.markdown(ui.bar_subtopik(baris), unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown(ui.judul("Cakupan bank soal", "Soal unik yang pernah kamu kerjakan"),
                    unsafe_allow_html=True)
        baris = [
            (k, min(cakupan.get(k, 0), hitung_soal(k)), hitung_soal(k))
            for k in KATEGORI if hitung_soal(k)
        ]
        if baris:
            st.markdown(ui.bar_cakupan(baris), unsafe_allow_html=True)
        else:
            st.caption("Belum ada bank soal.")


# ---------- Tab Latihan ----------
def form_latihan():
    uid = PENGGUNA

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

    opsi_jenis = list(JENIS.keys()) if database_aktif() else ["acak"]
    jenis = st.radio("Jenis soal", opsi_jenis, format_func=lambda j: JENIS[j])
    if not database_aktif():
        st.caption("Database belum dikonfigurasi: jenis soal baru dan ulang soal salah tidak tersedia.")

    n_salah = None
    if jenis == "salah":
        try:
            n_salah = len(ambil_id_salah(uid, kode))
        except Exception:
            n_salah = 0
            st.error("Gagal membaca riwayat dari database.")
        if n_salah:
            st.caption(f"Ada {n_salah} soal {kode} yang perlu kamu ulang.")
        else:
            st.info(f"Belum ada soal {kode} yang salah. Kerjakan sesi dulu.")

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

    nonaktif = tersedia == 0 or (jenis == "salah" and not n_salah)
    if st.button("Mulai", type="primary", disabled=nonaktif, key="btn_mulai"):
        mulai_sesi(kode, jumlah, mode, menit, fokus, jenis)


# ---------- Tab Riwayat ----------
def tab_riwayat():
    uid = PENGGUNA
    if not database_aktif():
        st.info("Database belum dikonfigurasi.")
        return

    try:
        riwayat = ambil_riwayat(uid, limit=50)
    except Exception:
        galat_db()
        return

    if not riwayat:
        st.info("Belum ada riwayat. Selesaikan satu sesi dulu.")
        return

    st.dataframe(
        [
            {
                "Waktu": r["waktu"].strftime("%d-%m-%Y %H:%M"),
                "Materi": r["kategori"],
                "Soal": r["jumlah_soal"],
                "Benar": r["benar"],
                "Akurasi": round(r["benar"] / r["jumlah_soal"] * 100),
                "Skor": r["skor"],
                "Durasi": format_durasi(r["durasi_detik"]),
            }
            for r in riwayat
        ],
        hide_index=True,
        column_config={
            "Akurasi": st.column_config.ProgressColumn(
                "Akurasi", min_value=0, max_value=100, format="%d%%"
            )
        },
    )


def halaman_beranda():
    bar_atas()
    tab1, tab2, tab3 = st.tabs(["🏠 Dashboard", "✏️ Latihan", "🕘 Riwayat"])
    with tab1:
        tab_dashboard()
    with tab2:
        form_latihan()
    with tab3:
        tab_riwayat()


# ---------- Halaman sesi ----------
def halaman_sesi():
    sesi = st.session_state.sesi
    daftar_soal = sesi["soal"]
    total = len(daftar_soal)
    i = sesi["index"]
    soal = daftar_soal[i]
    jawaban = sesi["jawaban"]
    terjawab = len(jawaban)

    st.title(f"Sesi {sesi['kategori']}")
    if sesi["catatan"]:
        st.caption(f"ℹ️ {sesi['catatan']}")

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
        key=f"radio_{sesi['uid']}_{soal['id']}",
        on_change=simpan_jawaban,
        args=(soal["id"],),
        label_visibility="collapsed",
    )

    kiri, kanan = st.columns(2)
    kiri.button("⬅️ Sebelumnya", on_click=pindah, args=(i - 1,),
                disabled=(i == 0), width="stretch")
    kanan.button("Berikutnya ➡️", on_click=pindah, args=(i + 1,),
                 disabled=(i == total - 1), width="stretch")

    st.divider()
    st.caption("Navigasi soal (✅ = sudah dijawab)")
    for awal in range(0, total, 5):
        kolom = st.columns(5)
        for j, kol in enumerate(kolom):
            n = awal + j
            if n < total:
                tanda = "✅ " if daftar_soal[n]["id"] in jawaban else ""
                kol.button(
                    f"{tanda}{n + 1}",
                    key=f"nav_{n}",
                    on_click=pindah,
                    args=(n,),
                    type="primary" if n == i else "secondary",
                    width="stretch",
                )

    st.divider()
    st.button(
        "Selesai",
        type="primary",
        on_click=selesaikan,
        disabled=(terjawab < total),
        width="stretch",
    )
    if terjawab < total:
        st.caption(f"Jawab {total - terjawab} soal lagi untuk membuka tombol Selesai.")


# ---------- Halaman hasil + pembahasan ----------
def halaman_selesai():
    sesi = st.session_state.sesi
    hasil = hitung_hasil(sesi)

    if sesi["simpan"] == "belum":
        if database_aktif():
            with st.spinner("Menyimpan hasil..."):
                ok = simpan_sesi(sesi["pengguna"], sesi, hasil)
            sesi["simpan"] = "ok" if ok else "gagal"
        else:
            sesi["simpan"] = "tamu"

    st.title("🎉 Hasil Latihan")

    if sesi["simpan"] == "ok":
        st.caption("✅ Hasil tersimpan.")
    elif sesi["simpan"] == "gagal":
        st.error("Hasil gagal disimpan ke database.")
        st.button("Coba simpan lagi", on_click=coba_simpan_lagi)
    else:
        st.caption("Database belum dikonfigurasi: hasil tidak disimpan.")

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
    soal_salah = [d["soal"] for d in hasil["detail"] if not d["benar"]]
    kiri, kanan = st.columns(2)
    if soal_salah:
        kiri.button(
            f"🔁 Ulangi {len(soal_salah)} soal yang salah",
            on_click=ulangi_salah,
            args=(sesi["kategori"], soal_salah, sesi["mode"], sesi["menit"], sesi["fokus"]),
            width="stretch",
        )
    kanan.button("Kembali ke beranda", on_click=keluar_sesi, type="primary", width="stretch")


# ---------- Router ----------
if "sesi" not in st.session_state:
    st.session_state.sesi = None

st.markdown(ui.css(), unsafe_allow_html=True)  # tema gelap untuk semua halaman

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