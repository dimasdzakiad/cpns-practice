"""Menjalankan JavaScript kecil di halaman aplikasi."""
import streamlit as st


def jalankan_js(js: str):
    """Eksekusi JS di halaman utama (bukan di iframe), jadi `window` = jendela aplikasi.

    st.components.v1.html sudah deprecated; st.html dengan unsafe_allow_javascript
    adalah penggantinya. JANGAN pernah memasukkan input pengguna ke dalam `js`.
    """
    st.html(f"<script>{js}</script>", unsafe_allow_javascript=True)