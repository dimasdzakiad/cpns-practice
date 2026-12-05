import time

import streamlit as st

from modules.loader import ambil_acak, hitung_soal
from modules.scoring import hitung_hasil

st.set_page_config(page_title="Latihan CPNS", page_icon="📘", layout="centered")

KATEGORI = {
    "TWK": {"nama": "Tes Wawasan Kebangsaan", "ikon": "🇮🇩"},
    "TIU": {"nama": "Tes Intelegensia Umum", "ikon": "🧠"},
    "TKP": {"nama": "Tes Karakteristik Pribadi", "ikon": "🤝"},
}


# ---------- Callback ----------
def pindah(nomor: int):
    st.session_state.sesi["index"] = nomor


def simpan_jawaban(id_soal: str):
    st.session_state.sesi["jawaban"][id_soal] = st.session_state[f"radio_{id_soal}"]


def selesaikan():
    sesi = st.session_state.sesi
    sesi["durasi"] = time.time() - sesi["mulai"]
    sesi["selesai"] = True


def keluar_sesi():
    st.session_state.sesi = None


def format_durasi(detik: float) -> str:
    menit, sisa = divmod(int(detik), 60)
    return f"{menit} mnt {sisa} dtk"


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
            "jawaban": {},
            "index": 0,
            "selesai": False,
            "mulai": time.time(),
            "durasi": 0,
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

    st.title("🎉 Hasil Latihan")

    # Ringkasan angka
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Skor", hasil["skor"])
    k2.metric("Benar", hasil["benar"])
    k3.metric("Salah", hasil["salah"])
    k4.metric("Waktu", format_durasi(sesi["durasi"]))

    if hasil["ambang"]:
        st.caption(
            f"Nilai ambang {sesi['kategori']} (contoh): {hasil['ambang']}. "
            "Skor sesi pendek tidak bisa dibandingkan langsung dengan ambang tes penuh."
        )

    # Rangkuman per subtopik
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

    # Pembahasan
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
        ikon = "✅" if d["benar"] else "❌"
        with st.expander(f"{ikon} Soal {d['nomor']} - {soal['subtopik']}"):
            st.write(soal["pertanyaan"])

            for huruf, teks in soal["opsi"].items():
                teks_opsi = f"**{huruf}.** {teks}"
                if huruf == soal["kunci"]:
                    st.success(f"{teks_opsi}  ← kunci jawaban")
                elif huruf == d["jawaban"]:
                    st.error(f"{teks_opsi}  ← jawabanmu")
                else:
                    st.write(teks_opsi)

            st.info(f"**Pembahasan:** {soal['pembahasan']}")

    if tampil == "Hanya yang salah" and hasil["salah"] == 0:
        st.success("Tidak ada soal yang salah.")

    st.divider()
    st.button("Kembali ke beranda", on_click=keluar_sesi, type="primary")


# ---------- Router sederhana ----------
if "sesi" not in st.session_state:
    st.session_state.sesi = None

if st.session_state.sesi is None:
    halaman_beranda()
elif st.session_state.sesi["selesai"]:
    halaman_selesai()
else:
    halaman_sesi()