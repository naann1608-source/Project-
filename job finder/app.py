"""
app.py — KerjaCerdas: Aplikasi Sistem Cerdas Pencari Lowongan Kerja
Metode AI   : SEARCHING (BFS + Best-First Search, pembanding Linear Search)
Framework   : Streamlit
Jalankan    : streamlit run app.py
"""
import html
from pathlib import Path

import pandas as pd
import streamlit as st

from search_engine import (BOBOT, Kriteria, best_first_search, linear_search,
                           muat_data, semua_skill)

BASE_DIR = Path(__file__).parent

st.set_page_config(
    page_title="KerjaCerdas — Pencari Lowongan Kerja",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="auto",
)


# ---------------------------------------------------------------------------
# Utilitas
# ---------------------------------------------------------------------------
def muat_css() -> None:
    css = (BASE_DIR / "assets" / "style.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


@st.cache_data
def ambil_data() -> pd.DataFrame:
    return muat_data(BASE_DIR / "data" / "lowongan.csv")


def esc(teks) -> str:
    return html.escape(str(teks))


def format_gaji(a: float, b: float) -> str:
    return f"Rp {a:g} – {b:g} juta / bulan"


def html_statistik(items: list[tuple[str, str, str]]) -> str:
    kotak = "".join(
        f'<div class="stat"><div class="stat-icon">{ikon}</div>'
        f'<div><div class="stat-label">{esc(label)}</div>'
        f'<div class="stat-value">{esc(nilai)}</div></div></div>'
        for ikon, label, nilai in items
    )
    return f'<div class="stat-grid">{kotak}</div>'


def html_kartu(job: dict, peringkat: int) -> str:
    skor = job["skor"]
    cocok = job["skill_cocok"]

    chips = []
    for s in job["skill_list"]:
        if s in cocok:
            kelas = "chip match" if cocok[s] == 0 else "chip related"
        else:
            kelas = "chip"
        chips.append(f'<span class="{kelas}">{esc(s)}</span>')

    if skor is None:
        badge = '<div class="score exact" title="Cocok persis">✓</div>'
        bar = ""
    else:
        warna = "high" if skor >= 70 else "mid" if skor >= 45 else "low"
        badge = f'<div class="score {warna}" title="Nilai heuristik h(n)">{skor:.0f}<small>%</small></div>'
        bar = f'<div class="bar"><div class="bar-fill {warna}" style="width:{skor}%"></div></div>'

    alasan = "".join(f"<li>{esc(a)}</li>" for a in job["alasan"][:4])

    return (
        '<div class="job-card">'
        f'<div class="job-head"><div><span class="rank">#{peringkat}</span>'
        f'<div class="job-title">{esc(job["posisi"])}</div>'
        f'<div class="job-company">🏢 {esc(job["perusahaan"])}</div></div>{badge}</div>'
        '<div class="job-meta">'
        f'<span>📍 {esc(job["lokasi"])}</span><span>🕒 {esc(job["tipe"])}</span>'
        f'<span>⏳ min {job["pengalaman_min"]} th</span><span>🎓 {esc(job["pendidikan"])}</span>'
        '</div>'
        f'<div class="job-salary">💰 {format_gaji(job["gaji_min"], job["gaji_max"])}</div>'
        f'<p class="job-desc">{esc(job["deskripsi"])}</p>'
        f'<div class="chips">{"".join(chips)}</div>'
        f'{bar}'
        f'<ul class="reasons">{alasan}</ul>'
        '</div>'
    )


# ---------------------------------------------------------------------------
# Tampilan
# ---------------------------------------------------------------------------
muat_css()
df = ambil_data()

st.markdown(
    '<div class="hero">'
    '<span class="tag">🧠 Sistem Cerdas · Metode Searching</span>'
    '<h1>KerjaCerdas</h1>'
    '<p>Temukan lowongan kerja paling cocok dengan profilmu. Skill kamu diperluas '
    'memakai <b>Breadth-First Search</b>, lalu lowongan diurutkan memakai '
    '<b>Best-First Search</b> berbasis heuristik.</p>'
    '</div>',
    unsafe_allow_html=True,
)

# ---- Sidebar: pengaturan algoritma ----------------------------------------
with st.sidebar:
    st.markdown("## 🧠 Pengaturan Algoritma")
    algoritma = st.radio(
        "Metode pencarian",
        ["Best-First Search (Heuristik)", "Linear Search (Pencarian Buta)"],
        help="Best-First memakai heuristik h(n). Linear memeriksa data satu per "
             "satu dan hanya menerima yang cocok persis.",
    )
    pakai_linear = algoritma.startswith("Linear")
    kedalaman_bfs = st.slider("Kedalaman BFS (perluasan skill)", 0, 2, 1,
                              disabled=pakai_linear,
                              help="0 = hanya skill yang kamu pilih; 1–2 = ikut skill terkait.")
    top_k = st.slider("Jumlah hasil maksimum (Top-K)", 3, 40, 10, disabled=pakai_linear)
    skor_min = st.slider("Ambang skor minimum (%)", 0, 90, 30, step=5, disabled=pakai_linear)

    st.markdown("### ⚖️ Bobot Heuristik")
    st.dataframe(
        pd.DataFrame({"Komponen": [k.replace("_", " ").title() for k in BOBOT],
                      "Bobot": list(BOBOT.values())}),
        hide_index=True,
    )
    st.caption("Hanya kriteria yang kamu isi yang ikut dihitung, lalu dinormalkan ke 0–100.")

# ---- Form pencarian (di area utama agar nyaman di HP) ----------------------
with st.form("form_cari"):
    kol1, kol2 = st.columns([3, 2])
    kata_kunci = kol1.text_input("🔎 Kata kunci / posisi",
                                 placeholder="mis. data analyst, python, desain")
    lokasi = kol2.selectbox("📍 Lokasi", ["Semua"] + sorted(df["lokasi"].unique()))

    with st.expander("⚙️ Filter lanjutan (skill, pengalaman, gaji, tipe)", expanded=False):
        skills = st.multiselect("🛠️ Skill yang kamu kuasai", semua_skill(df),
                                placeholder="Pilih satu atau lebih skill")
        f1, f2 = st.columns(2)
        pengalaman = f1.slider("⏳ Pengalaman kerja (tahun)", 0, 10, 0)
        gaji = f2.number_input("💰 Gaji harapan (juta/bulan, 0 = abaikan)",
                               min_value=0.0, max_value=100.0, value=0.0, step=0.5)
        f3, f4 = st.columns(2)
        tipe = f3.multiselect("🕒 Tipe pekerjaan", sorted(df["tipe"].unique()),
                              placeholder="Semua tipe")
        kategori = f4.multiselect("🗂️ Kategori", sorted(df["kategori"].unique()),
                                  placeholder="Semua kategori")

    st.form_submit_button("🔍 Cari Lowongan", type="primary")

kriteria = Kriteria(kata_kunci=kata_kunci, skills=skills, lokasi=lokasi,
                    pengalaman=pengalaman, gaji_harapan=gaji, tipe=tipe, kategori=kategori)

if pakai_linear:
    hasil = linear_search(df, kriteria)
else:
    hasil = best_first_search(df, kriteria, kedalaman_bfs, top_k, skor_min)

st.markdown(html_statistik([
    ("📦", "Total lowongan", str(len(df))),
    ("🎯", "Hasil ditemukan", str(len(hasil.lowongan))),
    ("🧭", "Node dikunjungi", f"{hasil.node_dikunjungi} / {hasil.node_dibangkitkan}"),
    ("⚡", "Waktu proses", f"{hasil.waktu_ms:.2f} ms"),
]), unsafe_allow_html=True)

tab_hasil, tab_proses, tab_metode, tab_data = st.tabs(
    ["💼 Hasil", "🔎 Proses Pencarian", "📚 Cara Kerja", "🗂️ Dataset"])

# ---- Tab Hasil -------------------------------------------------------------
with tab_hasil:
    if not hasil.lowongan:
        st.warning("Tidak ada lowongan yang memenuhi kriteria. Coba kurangi filter, "
                   "turunkan ambang skor, atau gunakan Best-First Search.")
    else:
        st.caption(f"Algoritma: **{hasil.algoritma}** · "
                   "Chip ungu = skill sama · chip biru = skill terkait hasil BFS")
        kartu = "".join(html_kartu(j, i) for i, j in enumerate(hasil.lowongan, 1))
        st.markdown(f'<div class="job-grid">{kartu}</div>', unsafe_allow_html=True)

# ---- Tab Proses Pencarian --------------------------------------------------
with tab_proses:
    if not pakai_linear:
        st.subheader("1️⃣ Breadth-First Search — perluasan skill")
        if hasil.jejak_bfs:
            st.write("Mulai dari skill yang kamu pilih (level 0), BFS menelusuri graf "
                     "relasi skill tingkat demi tingkat memakai antrian FIFO.")
            st.dataframe(pd.DataFrame(hasil.jejak_bfs), hide_index=True)
        else:
            st.info("Belum ada skill dipilih, jadi BFS tidak dijalankan. "
                    "Pilih skill di **Filter lanjutan**.")

        st.subheader("2️⃣ Best-First Search — urutan node yang dikembangkan")
        st.write(f"{hasil.node_dibangkitkan} node dimasukkan ke *open list* (priority queue). "
                 "Node dengan h(n) tertinggi diambil lebih dulu.")
        if hasil.jejak:
            st.dataframe(
                pd.DataFrame(hasil.jejak), hide_index=True,
                column_config={"h(n)": st.column_config.ProgressColumn(
                    "h(n)", min_value=0, max_value=100, format="%.1f")},
            )
        if hasil.lowongan:
            st.subheader("3️⃣ Rincian nilai heuristik per kriteria")
            rinci = pd.DataFrame([
                {"Posisi": j["posisi"],
                 **{k.replace("_", " ").title(): round(v * 100) for k, v in j["rincian"].items()},
                 "h(n)": j["skor"]}
                for j in hasil.lowongan
            ])
            st.dataframe(rinci, hide_index=True)
    else:
        st.subheader("Linear Search — pemeriksaan data satu per satu")
        st.write("Setiap lowongan diperiksa berurutan dari baris pertama sampai terakhir. "
                 "Lowongan diterima hanya jika **semua** kriteria cocok persis.")
        st.dataframe(pd.DataFrame(hasil.jejak), hide_index=True)

# ---- Tab Cara Kerja --------------------------------------------------------
with tab_metode:
    st.markdown("""
### Metode Knowledge Base: **Searching**

Aplikasi ini memodelkan pencarian lowongan sebagai **masalah pencarian (search problem)**:

| Komponen | Pada aplikasi ini |
|---|---|
| **State / Node** | Setiap lowongan kerja (dan setiap skill pada graf skill) |
| **Initial state** | Profil & kriteria yang kamu masukkan |
| **Goal** | Top-K lowongan dengan nilai h(n) ≥ ambang |
| **Knowledge base** | Dataset lowongan + graf relasi skill |
| **Heuristik h(n)** | Skor kecocokan 0–100 dari skill, kata kunci, lokasi, pengalaman, gaji |

#### 1. Breadth-First Search (BFS)
Graf skill berisi relasi seperti `python — django`, `python — machine learning`.
BFS memakai **antrian FIFO** untuk menelusuri skill tetangga level demi level,
sehingga lowongan yang membutuhkan skill *terkait* juga bisa ditemukan.
Bobot skill: level 0 = 1, level 1 = 0,5, level 2 = 0,33.

#### 2. Best-First Search
Semua lowongan yang lolos filter dimasukkan ke **open list** (priority queue / heap)
dengan prioritas h(n). Setiap langkah, node dengan h(n) terbesar diambil.
Pencarian berhenti saat Top-K tercapai atau h(n) turun di bawah ambang (*pruning*).

```
h(n) = Σ (bobot_i × nilai_i) / Σ bobot_aktif × 100
bobot: skill 40, kata kunci 30, lokasi 15, pengalaman 10, gaji 5
```

#### 3. Linear Search (pembanding)
Pencarian **buta** (uninformed): memeriksa data satu per satu tanpa heuristik.
Hasilnya hanya lowongan yang cocok persis, tanpa urutan relevansi.
Bandingkan keduanya lewat sidebar untuk melihat keunggulan pencarian heuristik.
""")

# ---- Tab Dataset -----------------------------------------------------------
with tab_data:
    st.write(f"Basis pengetahuan berisi **{len(df)} lowongan** (data contoh/fiktif).")
    st.dataframe(df.drop(columns=["skill_list"]), hide_index=True)

st.markdown('<div class="footer">KerjaCerdas · Tugas Sistem Cerdas · Metode Searching '
            '(BFS + Best-First Search) · dibuat dengan Streamlit</div>',
            unsafe_allow_html=True)
