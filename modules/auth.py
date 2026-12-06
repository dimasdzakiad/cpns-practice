"""Login dengan Supabase Auth (email + password).

Identitas pengguna = UUID akun Supabase (bukan email), jadi riwayat selalu milik akun itu.
Sesi bertahan setelah refresh lewat cookie berisi refresh token.
"""
import json
import re
from urllib.parse import unquote

import streamlit as st
from supabase import create_client

from modules.browser import jalankan_js

COOKIE = "cpns_rt"
MAKS_UMUR = 60 * 60 * 24 * 30  # 30 hari
POLA_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _konfig():
    """Baca url dan key dari secrets, dibersihkan dari kesalahan ketik yang umum."""
    s = st.secrets["supabase"]
    url = str(s["url"]).strip().strip('"').rstrip("/")
    key = str(s["key"]).strip().strip('"')
    if url and not url.startswith("http"):
        url = "https://" + url
    return url, key


def auth_aktif() -> bool:
    try:
        url, key = _konfig()
        return bool(url and key)
    except Exception:
        return False


def _klien():
    """Klien BARU di setiap pemanggilan.

    Jangan di-cache atau dibagi antar pengguna: klien Supabase menyimpan sesi login
    di dalam dirinya, jadi klien bersama bisa membocorkan login satu orang ke orang lain.
    """
    url, key = _konfig()
    return create_client(url, key)


def diagnosa() -> list[tuple[str, str]]:
    """Periksa konfigurasi Supabase Auth. Return daftar (status, pesan): ok | gagal | info."""
    import httpx

    try:
        url, key = _konfig()
    except Exception:
        return [("gagal", "Bagian [supabase] di secrets belum ada, atau 'url' dan 'key' belum lengkap.")]
    if not url or not key:
        return [("gagal", "'url' atau 'key' di bagian [supabase] masih kosong.")]
    if key.startswith("sb_secret_") or "service_role" in key:
        return [("gagal", "Kamu memakai kunci RAHASIA. Pakai Publishable key (sb_publishable_...) atau anon key.")]

    try:
        r = httpx.get(f"{url}/auth/v1/settings", headers={"apikey": key}, timeout=10)
    except Exception as e:
        return [("gagal", f"Tidak bisa menghubungi {url}. Periksa Project URL ({type(e).__name__}).")]
    if r.status_code in (401, 403):
        return [("ok", "Project URL terjangkau."), ("gagal", "API key ditolak. Salin ulang Publishable key.")]
    if r.status_code != 200:
        return [("gagal", f"Supabase membalas status {r.status_code}. Periksa Project URL.")]

    d = r.json()
    hasil = [("ok", "Project URL dan API key valid.")]
    if d.get("disable_signup"):
        hasil.append(("gagal", "Pendaftaran akun baru dimatikan di Supabase."))
    if not d.get("external", {}).get("email", True):
        hasil.append(("gagal", "Provider Email nonaktif. Aktifkan di Authentication -> Sign In / Providers."))
    if d.get("mailer_autoconfirm"):
        hasil.append(("ok", "Confirm email mati: daftar langsung bisa masuk."))
    else:
        hasil.append((
            "gagal",
            "Confirm email MASIH AKTIF. Email konfirmasi bawaan Supabase hanya terkirim ke anggota tim, "
            "jadi pendaftar umum tidak bisa masuk. Matikan di Authentication -> Sign In / Providers -> Email.",
        ))
    return hasil


# ---------- Status login ----------
def pengguna() -> dict | None:
    return st.session_state.get("auth_user")


def id_pengguna() -> str:
    u = pengguna()
    return u["id"] if u else ""


def email_pengguna() -> str:
    u = pengguna()
    return u["email"] if u else ""


def _simpan(resp):
    user, sesi = resp.user, resp.session
    st.session_state["auth_user"] = {"id": str(user.id), "email": user.email or ""}
    st.session_state["auth_token"] = {"akses": sesi.access_token, "refresh": sesi.refresh_token}
    st.session_state["_cookie"] = sesi.refresh_token  # tulis ke cookie di run ini


def _pesan_error(e: Exception) -> str:
    t = str(e).lower()
    if "invalid login" in t:
        return "Email atau password salah."
    if "not confirmed" in t:
        return "Email belum dikonfirmasi. Matikan 'Confirm email' di Supabase, atau cek kotak masukmu."
    if "already" in t and "regist" in t:
        return "Email ini sudah terdaftar. Silakan masuk."
    if "rate limit" in t or "too many" in t or "429" in t:
        return "Terlalu banyak percobaan atau batas email Supabase tercapai. Coba lagi nanti."
    if "not authorized" in t:
        return "Email tujuan belum diizinkan (SMTP bawaan Supabase). Matikan 'Confirm email'."
    if "invalid url" in t or "connect" in t or "getaddrinfo" in t or "name or service" in t:
        return "Tidak bisa terhubung ke Supabase. Periksa Project URL di secrets."
    if "invalid api key" in t or "apikey" in t:
        return "API key ditolak. Periksa Publishable key di secrets."
    if "password" in t and ("least" in t or "weak" in t or "short" in t):
        return "Password terlalu pendek atau lemah."
    if "signups not allowed" in t or "signup is disabled" in t:
        return "Pendaftaran akun baru dimatikan di Supabase."
    return f"Gagal ({type(e).__name__}): {str(e)[:160]}"


def masuk(email: str, password: str):
    email = email.strip().lower()
    if not POLA_EMAIL.match(email) or not password:
        return False, "Isi email dan password dengan benar."
    try:
        _simpan(_klien().auth.sign_in_with_password({"email": email, "password": password}))
        return True, ""
    except Exception as e:
        return False, _pesan_error(e)


def daftar(email: str, password: str):
    """Return (status, pesan). status: 'masuk' | 'cek_email' | 'gagal'."""
    email = email.strip().lower()
    if not POLA_EMAIL.match(email):
        return "gagal", "Format email tidak valid."
    if len(password) < 8:
        return "gagal", "Password minimal 8 karakter."
    try:
        resp = _klien().auth.sign_up({"email": email, "password": password})
    except Exception as e:
        return "gagal", _pesan_error(e)
    if resp.session:  # 'Confirm email' dimatikan -> langsung login
        _simpan(resp)
        return "masuk", ""
    return "cek_email", "Akun dibuat. Cek emailmu untuk konfirmasi, lalu masuk."


def keluar():
    """Callback tombol Keluar."""
    tok = st.session_state.get("auth_token")
    if tok:
        try:
            k = _klien()
            k.auth.set_session(tok["akses"], tok["refresh"])
            k.auth.sign_out()  # cabut sesi di sisi server Supabase
        except Exception:
            pass
    st.session_state.pop("auth_user", None)
    st.session_state.pop("auth_token", None)
    st.session_state["_cookie"] = "hapus"
    st.session_state["sesi"] = None


# ---------- Sesi bertahan lewat cookie ----------
def pulihkan_sesi():
    """Dipanggil di awal setiap run. Login ulang otomatis dari cookie (sekali per sesi browser)."""
    if pengguna() or st.session_state.get("_pulih") or not auth_aktif():
        return
    st.session_state["_pulih"] = True
    try:
        token = unquote(st.context.cookies.get(COOKIE) or "")
    except Exception:
        token = ""
    if not token:
        return
    try:
        _simpan(_klien().auth.refresh_session(token))
    except Exception:
        st.session_state["_cookie"] = "hapus"  # token basi/dicabut


def sinkron_cookie():
    """Tulis atau hapus cookie di browser kalau ada permintaan."""
    nilai = st.session_state.pop("_cookie", None)
    if nilai is None:
        return
    if nilai == "hapus":
        aksi = f"document.cookie = '{COOKIE}=; Max-Age=0; Path=/; SameSite=Lax' + sec;"
    else:
        aman = json.dumps(nilai).replace("</", "<\\/")
        aksi = (
            f"document.cookie = '{COOKIE}=' + encodeURIComponent({aman}) "
            f"+ '; Max-Age={MAKS_UMUR}; Path=/; SameSite=Lax' + sec;"
        )
    jalankan_js(f"const sec = location.protocol === 'https:' ? '; Secure' : ''; {aksi}")