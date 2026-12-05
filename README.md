# CPNS Practice: Latihan SKD Harian

Aplikasi web latihan soal SKD CPNS (TWK, TIU, TKP) dengan pembahasan per soal.

**Demo:** (isi link setelah deploy)

## Fitur
- Pilih materi, jumlah soal, dan mode (dengan/tanpa waktu)
- Timer hitung mundur dengan auto-submit saat waktu habis
- Mode fokus: menu disembunyikan dan ada peringatan saat menutup tab
- Penilaian otomatis, rangkuman per subtopik, dan pembahasan tiap soal

## Menjalankan di komputer
```bash
git clone https://github.com/USERNAME/cpns-practice.git
cd cpns-practice
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Keterbatasan
- Web tidak bisa benar-benar mengunci layar; mode fokus hanya menyembunyikan jalan keluar di dalam aplikasi dan memberi peringatan.
- Refresh halaman menghapus sesi yang sedang berjalan.
- Soal dalam repo ini ditulis orisinal untuk latihan, bukan soal resmi.

## Teknologi
Python, Streamlit