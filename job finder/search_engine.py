"""
search_engine.py
================
Mesin pencarian lowongan kerja berbasis metode SEARCHING (Kecerdasan Buatan).

Algoritma yang dipakai:
1. Breadth-First Search (BFS)
   -> memperluas skill pengguna melalui graf relasi skill (knowledge base).
      Contoh: "python" -> "django", "machine learning", "sql", ...
2. Best-First Search (pencarian heuristik)
   -> setiap lowongan adalah sebuah node. Node dimasukkan ke OPEN LIST
      (priority queue / heap) dengan nilai heuristik h(n). Node dengan h(n)
      terbaik selalu dikembangkan lebih dulu sampai tujuan tercapai
      (Top-K lowongan ditemukan) atau h(n) di bawah ambang (pruning).
3. Linear / Sequential Search (pencarian buta)
   -> pembanding: memeriksa data satu per satu dari awal sampai akhir dan
      hanya menerima lowongan yang cocok persis dengan semua kriteria.
"""
from __future__ import annotations

import heapq
import re
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# 1. KNOWLEDGE BASE: graf relasi antar-skill (tak berarah)
# ---------------------------------------------------------------------------
_RELASI_SKILL: dict[str, list[str]] = {
    "python": ["django", "fastapi", "data analysis", "machine learning", "sql"],
    "machine learning": ["tensorflow", "pytorch", "nlp", "computer vision", "statistik"],
    "data analysis": ["excel", "sql", "visualisasi data", "power bi", "statistik"],
    "sql": ["mysql", "postgresql", "etl"],
    "javascript": ["react", "node.js", "vue", "html"],
    "html": ["css"],
    "php": ["laravel", "mysql"],
    "flutter": ["dart", "firebase"],
    "kotlin": ["android"],
    "rest api": ["node.js", "fastapi", "django"],
    "docker": ["kubernetes", "ci/cd", "linux", "cloud"],
    "linux": ["networking"],
    "networking": ["mikrotik", "cisco", "keamanan jaringan", "troubleshooting"],
    "keamanan jaringan": ["penetration testing"],
    "troubleshooting": ["hardware", "windows"],
    "figma": ["ui design", "prototyping"],
    "ui design": ["ux research"],
    "seo": ["copywriting", "google analytics"],
    "social media": ["canva", "copywriting", "fotografi"],
    "photoshop": ["illustrator", "desain grafis", "canva"],
    "video editing": ["premiere pro", "after effects"],
    "akuntansi": ["perpajakan", "excel"],
    "excel": ["microsoft office"],
    "microsoft office": ["administrasi"],
    "agile": ["scrum", "product management"],
    "komunikasi": ["negosiasi", "presentasi", "rekrutmen"],
    "manual testing": ["selenium"],
    "computer vision": ["opencv"],
    "etl": ["airflow"],
    "unity": ["c#", "3d modeling"],
    "r": ["statistik"],
    "riset": ["statistik"],
}


def bangun_graf(relasi: dict[str, list[str]]) -> dict[str, set[str]]:
    """Mengubah daftar relasi menjadi graf tak berarah (adjacency list)."""
    graf: dict[str, set[str]] = {}
    for asal, daftar_tujuan in relasi.items():
        for tujuan in daftar_tujuan:
            graf.setdefault(asal, set()).add(tujuan)
            graf.setdefault(tujuan, set()).add(asal)
    return graf


SKILL_GRAPH = bangun_graf(_RELASI_SKILL)

# Bobot tiap komponen fungsi heuristik h(n) (total 100)
BOBOT = {"skill": 40, "kata_kunci": 30, "lokasi": 15, "pengalaman": 10, "gaji": 5}


# ---------------------------------------------------------------------------
# 2. STRUKTUR DATA
# ---------------------------------------------------------------------------
@dataclass
class Kriteria:
    """Kriteria pencarian yang dimasukkan pengguna (= kondisi tujuan / goal)."""
    kata_kunci: str = ""
    skills: list[str] = field(default_factory=list)
    lokasi: str = "Semua"
    pengalaman: int = 0
    gaji_harapan: float = 0.0
    tipe: list[str] = field(default_factory=list)
    kategori: list[str] = field(default_factory=list)


@dataclass
class HasilPencarian:
    lowongan: list[dict]
    jejak: list[dict]
    jejak_bfs: list[dict]
    skill_meluas: dict[str, int]
    node_dibangkitkan: int
    node_dikunjungi: int
    waktu_ms: float
    algoritma: str


# ---------------------------------------------------------------------------
# 3. FUNGSI BANTU
# ---------------------------------------------------------------------------
def normalisasi(teks) -> str:
    return str(teks).strip().lower()


def pecah_skill(teks) -> list[str]:
    return [normalisasi(s) for s in str(teks).split(";") if s.strip()]


def tokenisasi(teks: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9+#./]+", normalisasi(teks)) if len(t) >= 2]


def bobot_kedalaman(d: int) -> float:
    """Semakin jauh skill dari skill asal, semakin kecil bobotnya: 1, 0.5, 0.33."""
    return round(1 / (1 + d), 2)


def muat_data(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["skill_list"] = df["skills"].apply(pecah_skill)
    return df


def semua_skill(df: pd.DataFrame) -> list[str]:
    hasil = set(SKILL_GRAPH)
    for daftar in df["skill_list"]:
        hasil.update(daftar)
    return sorted(hasil)


def lolos_filter(row: dict, k: Kriteria) -> bool:
    """Batasan keras (hard constraint): tipe & kategori."""
    if k.tipe and row["tipe"] not in k.tipe:
        return False
    if k.kategori and row["kategori"] not in k.kategori:
        return False
    return True


def teks_lowongan(row: dict) -> str:
    return normalisasi(" ".join([row["posisi"], row["kategori"], row["deskripsi"], row["skills"]]))


# ---------------------------------------------------------------------------
# 4. ALGORITMA 1: BREADTH-FIRST SEARCH (perluasan skill)
# ---------------------------------------------------------------------------
def bfs_perluas_skill(skills: list[str], graf: dict[str, set[str]], kedalaman_maks: int):
    """
    BFS dari setiap skill pengguna (node awal) di graf skill.
    Mengembalikan:
      - kedalaman : {skill: level BFS}
      - jejak     : urutan node yang dikunjungi (untuk ditampilkan)
    """
    kedalaman: dict[str, int] = {}
    antrian: deque[str] = deque()          # FIFO queue -> ciri khas BFS

    for s in skills:
        s = normalisasi(s)
        if s and s not in kedalaman:
            kedalaman[s] = 0
            antrian.append(s)

    jejak = []
    while antrian:
        node = antrian.popleft()
        d = kedalaman[node]
        jejak.append({
            "Urutan": len(jejak) + 1,
            "Skill (node)": node,
            "Level": d,
            "Bobot": bobot_kedalaman(d),
        })
        if d >= kedalaman_maks:
            continue
        for tetangga in sorted(graf.get(node, ())):
            if tetangga not in kedalaman:   # cegah kunjungan ulang
                kedalaman[tetangga] = d + 1
                antrian.append(tetangga)
    return kedalaman, jejak


# ---------------------------------------------------------------------------
# 5. FUNGSI HEURISTIK h(n)
# ---------------------------------------------------------------------------
def heuristik(row: dict, k: Kriteria, skill_meluas: dict[str, int]):
    """
    Menghitung h(n) = seberapa dekat lowongan n dengan tujuan (kriteria pengguna).
    Nilai 0–100. Hanya kriteria yang diisi pengguna yang ikut dihitung.
    """
    rincian: dict[str, float] = {}
    alasan: list[str] = []
    skill_cocok: dict[str, int] = {}

    # a) Kecocokan skill (memakai hasil BFS)
    if skill_meluas:
        total = 0.0
        for s in row["skill_list"]:
            if s in skill_meluas:
                d = skill_meluas[s]
                skill_cocok[s] = d
                total += bobot_kedalaman(d)
        rincian["skill"] = total / max(1, len(row["skill_list"]))
        langsung = [s for s, d in skill_cocok.items() if d == 0]
        terkait = [s for s, d in skill_cocok.items() if d > 0]
        if langsung:
            alasan.append("Skill sama: " + ", ".join(langsung))
        if terkait:
            alasan.append("Skill terkait (BFS): " + ", ".join(terkait))

    # b) Kata kunci
    token = tokenisasi(k.kata_kunci)
    if token:
        teks = teks_lowongan(row)
        cocok = [t for t in token if t in teks]
        rincian["kata_kunci"] = len(cocok) / len(token)
        if cocok:
            alasan.append("Kata kunci: " + ", ".join(cocok))

    # c) Lokasi
    if k.lokasi and k.lokasi != "Semua":
        if row["lokasi"] == k.lokasi:
            rincian["lokasi"] = 1.0
            alasan.append(f"Lokasi sesuai ({row['lokasi']})")
        elif row["lokasi"] == "Remote":
            rincian["lokasi"] = 0.7
            alasan.append("Bisa dikerjakan remote")
        else:
            rincian["lokasi"] = 0.0

    # d) Pengalaman (selalu dihitung)
    kurang = row["pengalaman_min"] - k.pengalaman
    if kurang <= 0:
        rincian["pengalaman"] = 1.0
        alasan.append("Pengalaman memenuhi")
    else:
        rincian["pengalaman"] = max(0.0, 1 - kurang / 3)

    # e) Gaji
    if k.gaji_harapan > 0:
        if row["gaji_max"] >= k.gaji_harapan:
            rincian["gaji"] = 1.0
            alasan.append("Gaji sesuai harapan")
        else:
            rincian["gaji"] = row["gaji_max"] / k.gaji_harapan

    total_bobot = sum(BOBOT[a] for a in rincian)
    skor = sum(BOBOT[a] * v for a, v in rincian.items()) / total_bobot * 100

    # f) Penalti relevansi: jika pengguna mengisi skill/kata kunci tetapi lowongan
    #    sama sekali tidak cocok, skor dipotong setengah agar lowongan yang hanya
    #    "kebetulan" sama lokasinya tidak naik ke atas.
    relevansi = [rincian[a] for a in ("skill", "kata_kunci") if a in rincian]
    if relevansi and max(relevansi) == 0:
        skor *= 0.5
        alasan.append("Tidak relevan dengan skill/kata kunci (penalti 50%)")
    return skor, rincian, alasan, skill_cocok


# ---------------------------------------------------------------------------
# 6. ALGORITMA 2: BEST-FIRST SEARCH
# ---------------------------------------------------------------------------
def best_first_search(df: pd.DataFrame, k: Kriteria, kedalaman_bfs: int = 1,
                      top_k: int = 10, skor_min: float = 30.0) -> HasilPencarian:
    t0 = time.perf_counter()

    # Langkah 1: perluas skill dengan BFS
    skill_meluas, jejak_bfs = (bfs_perluas_skill(k.skills, SKILL_GRAPH, kedalaman_bfs)
                               if k.skills else ({}, []))

    # Langkah 2: bangkitkan node & masukkan ke OPEN LIST (priority queue)
    open_list: list = []
    for urut, row in enumerate(df.to_dict("records")):
        if not lolos_filter(row, k):
            continue
        skor, rincian, alasan, cocok = heuristik(row, k, skill_meluas)
        # heapq = min-heap, maka skor dinegatifkan agar skor terbesar keluar dulu
        heapq.heappush(open_list, (-skor, urut, row, rincian, alasan, cocok))
    dibangkitkan = len(open_list)

    # Langkah 3: ambil node terbaik satu per satu (CLOSED LIST = hasil)
    hasil, jejak = [], []
    while open_list:
        neg_skor, _, row, rincian, alasan, cocok = heapq.heappop(open_list)
        skor = -neg_skor
        langkah = {"Langkah": len(jejak) + 1, "Posisi": row["posisi"],
                   "Perusahaan": row["perusahaan"], "h(n)": round(skor, 1)}
        if skor < skor_min:
            langkah["Status"] = "✂️ Dipangkas: h(n) < ambang, pencarian berhenti"
            jejak.append(langkah)
            break
        langkah["Status"] = "✅ Diterima"
        jejak.append(langkah)
        hasil.append({**row, "skor": round(skor, 1), "rincian": rincian,
                      "alasan": alasan, "skill_cocok": cocok})
        if len(hasil) >= top_k:          # tujuan tercapai
            break

    return HasilPencarian(
        lowongan=hasil, jejak=jejak, jejak_bfs=jejak_bfs, skill_meluas=skill_meluas,
        node_dibangkitkan=dibangkitkan, node_dikunjungi=len(jejak),
        waktu_ms=(time.perf_counter() - t0) * 1000, algoritma="Best-First Search",
    )


# ---------------------------------------------------------------------------
# 7. ALGORITMA 3: LINEAR / SEQUENTIAL SEARCH (pencarian buta, pembanding)
# ---------------------------------------------------------------------------
def linear_search(df: pd.DataFrame, k: Kriteria) -> HasilPencarian:
    t0 = time.perf_counter()
    token = tokenisasi(k.kata_kunci)
    skill_user = {normalisasi(s) for s in k.skills}
    hasil, jejak = [], []

    for urut, row in enumerate(df.to_dict("records"), start=1):
        gagal = ""
        if not lolos_filter(row, k):
            gagal = "Tipe/kategori tidak sesuai"
        elif token and not all(t in teks_lowongan(row) for t in token):
            gagal = "Kata kunci tidak ditemukan"
        elif skill_user and not skill_user & set(row["skill_list"]):
            gagal = "Tidak ada skill yang sama"
        elif k.lokasi != "Semua" and row["lokasi"] != k.lokasi:
            gagal = "Lokasi berbeda"
        elif row["pengalaman_min"] > k.pengalaman:
            gagal = "Pengalaman kurang"
        elif k.gaji_harapan > 0 and row["gaji_max"] < k.gaji_harapan:
            gagal = "Gaji di bawah harapan"

        jejak.append({"Langkah": urut, "Posisi": row["posisi"], "Perusahaan": row["perusahaan"],
                      "Status": "✅ Cocok" if not gagal else f"❌ {gagal}"})
        if not gagal:
            sama = skill_user & set(row["skill_list"])
            hasil.append({**row, "skor": None, "rincian": {},
                          "alasan": ["Cocok persis dengan semua kriteria"],
                          "skill_cocok": {s: 0 for s in sama}})

    return HasilPencarian(
        lowongan=hasil, jejak=jejak, jejak_bfs=[], skill_meluas={},
        node_dibangkitkan=len(df), node_dikunjungi=len(jejak),
        waktu_ms=(time.perf_counter() - t0) * 1000, algoritma="Linear Search",
    )
