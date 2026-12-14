# 💼 KerjaCerdas — Sistem Cerdas Pencari Lowongan Kerja

Aplikasi web (Streamlit, dark mode, responsif) untuk mencari lowongan kerja memakai
metode Knowledge Base **Searching**:

| Algoritma | Fungsi |
|---|---|
| **Breadth-First Search (BFS)** | Memperluas skill pengguna lewat graf relasi skill (mis. `python → django, machine learning`) |
| **Best-First Search** | Mengurutkan lowongan memakai priority queue berdasarkan heuristik h(n) |
| **Linear Search** | Pembanding: pencarian buta, cocok persis, tanpa heuristik |

## Struktur folder

```
pencari-lowongan/
├── .streamlit/
│   └── config.toml      # tema dark mode
├── assets/
│   └── style.css        # tampilan kartu & tata letak responsif
├── data/
│   └── lowongan.csv     # basis pengetahuan (40 lowongan contoh/fiktif)
├── app.py               # antarmuka Streamlit
├── search_engine.py     # algoritma BFS, Best-First Search, Linear Search
├── requirements.txt
└── README.md
```

## Cara menjalankan (Windows + VS Code)

1. Instal **Python 3.10+** dari python.org (centang *Add python.exe to PATH*).
2. Instal **VS Code** dan ekstensi **Python** (Microsoft).
3. Buka folder `pencari-lowongan` di VS Code: *File → Open Folder*.
4. Buka terminal: *Terminal → New Terminal*, lalu jalankan:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

5. Browser terbuka otomatis di `http://localhost:8501`.
   Untuk mencoba di HP (satu Wi-Fi), buka alamat **Network URL** yang tampil di terminal.

> Jika muncul error *running scripts is disabled*, jalankan sekali:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` lalu aktifkan venv lagi.

Hentikan aplikasi dengan `Ctrl + C` di terminal.

### Masalah yang sering muncul

| Error | Solusi |
|---|---|
| `module 'types' has no attribute 'UnionType'` | Python yang dipakai versi beta (mis. 3.10.0b1). Buat venv dengan versi stabil: `py -3.13 -m venv .venv` |
| `DLL load failed ... The filename or extension is too long` | Path folder terlalu panjang. Pindahkan proyek ke path pendek, mis. `C:\proyek\pencari-lowongan`, lalu buat ulang `.venv` |
| `streamlit is not recognized` | venv belum aktif; jalankan `.\.venv\Scripts\Activate.ps1` atau pakai `python -m streamlit run app.py` |

## Skenario uji

| Input | Yang diamati |
|---|---|
| Skill `python`, lokasi `Semarang`, BFS 1 | Lowongan Python di Semarang teratas, lowongan data/ML ikut muncul lewat skill terkait |
| Kata kunci `designer`, pengalaman 0 lalu 1, Best-First vs Linear | Linear hanya menerima yang cocok persis (pengalaman 0 → tidak ada hasil); Best-First tetap memberi peringkat |
| Ubah ambang skor ke 70 | Tab *Proses Pencarian* menunjukkan node yang dipangkas |
