"""Komponen tampilan: CSS dan potongan HTML untuk dashboard."""
import html
from datetime import date, timedelta
from math import pi

BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def _rapat(teks: str) -> str:
    """Gabungkan baris tanpa indentasi, supaya Markdown tidak menganggapnya blok kode."""
    return "".join(baris.strip() for baris in teks.splitlines())


def warna_akurasi(persen: float) -> str:
    if persen >= 80:
        return "#34d399"
    if persen >= 60:
        return "#fbbf24"
    return "#f87171"


def css() -> str:
    return _rapat("""
<style>
:root { --bg:#12141f; --card:#1b1f33; --card2:#232842; --line:#2d3350;
        --text:#e8eaf6; --muted:#9aa3c7; --brand:#818cf8; }
.stApp { background:var(--bg); color:var(--text); }
.block-container { max-width:900px; padding-top:1rem; padding-bottom:3rem; }
.stApp [data-testid="stMarkdownContainer"], .stApp label,
.stApp [data-testid="stWidgetLabel"] p, .stApp [data-testid="stMetricValue"],
.stApp [data-testid="stMetricLabel"], .stApp h1, .stApp h2, .stApp h3 { color:var(--text); }
.stApp [data-testid="stCaptionContainer"] { color:var(--muted); }
[data-testid="stVerticalBlockBorderWrapper"] {
  background:var(--card); border:1px solid var(--line) !important; border-radius:18px !important;
  box-shadow:0 4px 18px rgba(0,0,0,.25);
}
.stButton > button, .stFormSubmitButton > button { border-radius:12px; font-weight:600; }
.stTabs [data-baseweb="tab-list"] {
  gap:.3rem; background:var(--card); padding:.3rem; border-radius:14px; border:1px solid var(--line);
}
.stTabs [data-baseweb="tab"] { border-radius:10px; padding:.4rem 1rem; height:auto; color:var(--muted); }
.stTabs [aria-selected="true"] { background:#2a2f5a; color:#c7d2fe; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display:none; }
.brand { display:flex; align-items:center; gap:.7rem; }
.brand .logo { width:40px; height:40px; border-radius:12px; display:grid; place-items:center;
  background:linear-gradient(135deg,#4f46e5,#7c3aed); font-size:1.2rem; }
.brand b { color:var(--text); font-size:1.05rem; }
.brand small { display:block; color:var(--muted); }
.hero { background:linear-gradient(135deg,#3730a3 0%,#5b21b6 100%); color:#fff;
  border:1px solid rgba(255,255,255,.08); border-radius:22px; padding:1.5rem 1.6rem;
  margin:.8rem 0 1rem 0; display:flex; justify-content:space-between; align-items:center;
  gap:1rem; flex-wrap:wrap; }
.hero h1 { color:#fff; margin:0; padding:0; font-size:1.65rem; line-height:1.2; }
.hero p { margin:.35rem 0 0 0; color:#e0e7ff; }
.chip { background:rgba(255,255,255,.16); color:#fff; border-radius:999px; padding:.4rem .9rem;
  font-weight:700; font-size:.92rem; white-space:nowrap; }
.kpis { display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:.7rem; margin-bottom:1rem; }
.kpi { background:var(--card); border:1px solid var(--line); border-radius:18px; padding:.9rem 1rem;
  box-shadow:0 4px 18px rgba(0,0,0,.25); }
.kpi .ic { width:36px; height:36px; border-radius:11px; display:grid; place-items:center;
  font-size:1.1rem; margin-bottom:.55rem; }
.kpi .v { font-size:1.7rem; font-weight:800; color:var(--text); line-height:1.1; }
.kpi .l { color:var(--muted); font-size:.82rem; margin-top:.15rem; }
.sec { font-weight:700; color:var(--text); margin:0 0 .6rem 0; font-size:1rem; }
.sub { color:var(--muted); font-size:.85rem; margin-bottom:.4rem; }
.ringbox { display:flex; flex-direction:column; align-items:center; }
.heat { display:grid; grid-auto-flow:column; grid-template-rows:repeat(7,14px);
  grid-auto-columns:14px; gap:3px; overflow-x:auto; padding-bottom:.3rem; }
.hm { border-radius:4px; background:#262b45; }
.hm.l1 { background:#3b3f86; } .hm.l2 { background:#5457c9; }
.hm.l3 { background:#7c83f5; } .hm.l4 { background:#a5b4fc; } .hm.kosong { background:transparent; }
.legend { display:flex; align-items:center; gap:4px; justify-content:flex-end;
  font-size:.75rem; color:var(--muted); margin-top:.3rem; }
.legend .hm { width:12px; height:12px; }
.bar-row { margin:.6rem 0; }
.bar-top { display:flex; justify-content:space-between; font-size:.88rem; margin-bottom:.25rem; color:var(--text); }
.bar-top span:last-child { color:var(--muted); }
.bar-bg { height:9px; background:#262b45; border-radius:999px; overflow:hidden; }
.bar-fg { height:100%; border-radius:999px; }
.fitur { display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:.7rem; margin:1rem 0; }
.fitur div { background:var(--card); border:1px solid var(--line); border-radius:16px; padding:1rem; }
.fitur b { color:var(--text); } .fitur p { margin:.3rem 0 0 0; color:var(--muted); font-size:.88rem; }
</style>
""")


def brand(email: str = "") -> str:
    ket = html.escape(email) if email else "Latihan SKD harian"
    return _rapat(f"""
<div class="brand"><div class="logo">📘</div>
<div><b>CPNS Practice</b><small>{ket}</small></div></div>
""")


def hero(judul: str, sub: str, chip: str = "") -> str:
    chip_html = f'<div class="chip">{html.escape(chip)}</div>' if chip else ""
    return _rapat(f"""
<div class="hero"><div><h1>{html.escape(judul)}</h1><p>{html.escape(sub)}</p></div>{chip_html}</div>
""")


def kpi_grid(item: list[tuple]) -> str:
    """item: (ikon, warna_latar, nilai, label)."""
    kartu = "".join(
        f'<div class="kpi"><div class="ic" style="background:{bg}">{ikon}</div>'
        f'<div class="v">{html.escape(str(nilai))}</div><div class="l">{html.escape(label)}</div></div>'
        for ikon, bg, nilai, label in item
    )
    return f'<div class="kpis">{kartu}</div>'


def judul(teks: str, sub: str = "") -> str:
    s = f'<div class="sub">{html.escape(sub)}</div>' if sub else ""
    return f'<div class="sec">{html.escape(teks)}</div>{s}'


def ring(persen: float, tengah: str, bawah: str) -> str:
    persen = max(0.0, min(persen, 1.0))
    r = 52
    keliling = 2 * pi * r
    return _rapat(f"""
<div class="ringbox">
<svg width="140" height="140" viewBox="0 0 130 130">
<circle cx="65" cy="65" r="{r}" fill="none" stroke="#2a2f4c" stroke-width="12"/>
<circle cx="65" cy="65" r="{r}" fill="none" stroke="#818cf8" stroke-width="12" stroke-linecap="round"
 stroke-dasharray="{keliling:.1f}" stroke-dashoffset="{keliling * (1 - persen):.1f}" transform="rotate(-90 65 65)"/>
<text x="65" y="62" text-anchor="middle" dominant-baseline="central" font-size="26" font-weight="800" fill="#e8eaf6">{html.escape(tengah)}</text>
<text x="65" y="86" text-anchor="middle" font-size="11" fill="#9aa3c7">{html.escape(bawah)}</text>
</svg></div>
""")


def _level(n: int) -> int:
    if n <= 0:
        return 0
    if n < 5:
        return 1
    if n < 10:
        return 2
    if n < 20:
        return 3
    return 4


def heatmap(per_hari: dict, hari_ini: date, minggu: int = 18) -> str:
    awal = hari_ini - timedelta(days=hari_ini.weekday()) - timedelta(weeks=minggu - 1)
    sel = []
    for w in range(minggu):
        for d in range(7):
            tgl = awal + timedelta(weeks=w, days=d)
            if tgl > hari_ini:
                sel.append('<div class="hm kosong"></div>')
                continue
            n = per_hari.get(tgl, 0)
            tip = f"{tgl.day} {BULAN[tgl.month - 1]} {tgl.year}: {n} soal"
            sel.append(f'<div class="hm l{_level(n)}" title="{tip}"></div>')
    legenda = (
        '<div class="legend">Sedikit '
        '<div class="hm"></div><div class="hm l1"></div><div class="hm l2"></div>'
        '<div class="hm l3"></div><div class="hm l4"></div> Banyak</div>'
    )
    return f'<div class="heat">{"".join(sel)}</div>{legenda}'


def bar_subtopik(baris: list[dict]) -> str:
    """baris: {nama, benar, total}. Diurutkan dari yang terlemah."""
    out = []
    for b in sorted(baris, key=lambda x: x["benar"] / x["total"]):
        persen = b["benar"] / b["total"] * 100
        out.append(
            f'<div class="bar-row"><div class="bar-top"><span>{html.escape(b["nama"])}</span>'
            f'<span>{persen:.0f}% · {b["benar"]}/{b["total"]}</span></div>'
            f'<div class="bar-bg"><div class="bar-fg" style="width:{persen:.0f}%;'
            f'background:{warna_akurasi(persen)}"></div></div></div>'
        )
    return "".join(out)


def bar_cakupan(baris: list[tuple]) -> str:
    """baris: (kode, unik, total)."""
    out = []
    for kode, unik, total in baris:
        persen = unik / total * 100 if total else 0
        out.append(
            f'<div class="bar-row"><div class="bar-top"><span>{html.escape(kode)}</span>'
            f'<span>{unik} / {total} soal</span></div>'
            f'<div class="bar-bg"><div class="bar-fg" style="width:{persen:.0f}%;background:#818cf8"></div></div></div>'
        )
    return "".join(out)


def fitur_landing() -> str:
    return _rapat("""
<div class="fitur">
<div><b>🎯 Latihan terarah</b><p>Pilih TWK, TIU, atau TKP, dengan atau tanpa batas waktu.</p></div>
<div><b>📝 Pembahasan lengkap</b><p>Setiap soal dijelaskan kenapa benar dan kenapa opsi lain salah.</p></div>
<div><b>📈 Pantau progres</b><p>Streak, target harian, dan analitik per subtopik.</p></div>
</div>
""")