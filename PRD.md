# 📄 PRD — Multi-Media Downloader Web App

| | |
|---|---|
| **Nama kerja** | MHUEHEHE |
| **Versi** | 0.1 (MVP) |
| **Status** | Draft untuk implementasi |
| **Pemilik** | *(nama Anda)* |

---

## Daftar Isi

1. [Ringkasan Produk](#1-ringkasan-produk)
2. [Latar Belakang & Tujuan](#2-latar-belakang--tujuan)
3. [Target Pengguna](#3-target-pengguna)
4. [Ruang Lingkup](#4-ruang-lingkup)
5. [User Stories](#5-user-stories)
6. [Functional Requirements](#6-functional-requirements)
7. [Non-Functional Requirements](#7-non-functional-requirements)
8. [Arsitektur & Tech Stack](#8-arsitektur--tech-stack)
9. [API Design](#9-api-design)
10. [Alur Kerja](#10-alur-kerja-flow)
11. [Legal & Etika](#11-legal--etika-wajib)
12. [Roadmap](#12-roadmap)
13. [Acceptance Criteria (MVP)](#13-acceptance-criteria-mvp)
14. [Risiko & Mitigasi](#14-risiko--mitigasi)

---

## 1. Ringkasan Produk

**MHUEHEHE** adalah web app yang memungkinkan pengguna mengunduh media (video, audio, gambar/galeri) dari berbagai platform hanya dengan menempelkan URL. Backend secara otomatis mendeteksi jenis URL lalu meneruskannya ke engine yang tepat:

- **yt-dlp** → video & audio
- **gallery-dl** → galeri gambar

---

## 2. Latar Belakang & Tujuan

### Masalah

Pengguna harus berpindah-pindah alat untuk mengunduh dari platform berbeda.

### Solusi

Satu antarmuka, satu input URL, deteksi otomatis, proses di background, progres real-time.

### Tujuan Terukur (MVP)

| # | Tujuan |
|---|--------|
| 1 | Mendukung minimal **3 platform video** populer (YouTube, TikTok, Instagram) dan **3 platform galeri** (Reddit, Pinterest, Imgur, Pixiv) — via engine bawaan |
| 2 | Waktu respons API **< 300 ms** untuk menerima job |
| 3 | Progres unduhan tampil **real-time** di browser |

---

## 3. Target Pengguna

- Pengguna umum yang ingin menyimpan media untuk penggunaan pribadi.
- Kreator yang ingin mengarsipkan konten miliknya sendiri.
- ⚠️ **Bukan** untuk redistribusi komersial konten berhak cipta.

---

## 4. Ruang Lingkup

### ✅ In-Scope (MVP)

| # | Fitur |
|---|-------|
| 1 | Input URL tunggal |
| 2 | Deteksi otomatis tipe media (video/audio/galeri) |
| 3 | Unduhan di background dengan antrean |
| 4 | Progres real-time via SSE |
| 5 | Halaman hasil unduhan dengan tombol "Download ke perangkat" |
| 6 | Pembersihan file otomatis setelah diunduh / setelah TTL |
| 7 | Daftar riwayat job di sisi klien (localStorage) |
| 8 | Penanganan error yang informatif |

### ❌ Out-of-Scope (MVP)

| # | Fitur |
|---|-------|
| 1 | Autentikasi pengguna |
| 2 | Batch URL / playlist besar |
| 3 | Bypass DRM, login berbayar, atau konten privat |
| 4 | Aplikasi mobile native |
| 5 | Pembayaran / monetisasi |
| 6 | Penyimpanan permanen di server |

---

## 5. User Stories

| # | Sebagai | Saya ingin | Agar |
|---|---------|------------|------|
| US-01 | pengguna | menempel URL YouTube dan mendapat file MP4 | unduhan cepat dan mudah |
| US-02 | pengguna | menempel URL TikTok dan mendapat MP4 tanpa watermark *(jika didukung engine)* | hasil bersih |
| US-03 | pengguna | menempel URL postingan Reddit berisi banyak gambar dan mendapat file ZIP | semua gambar terkumpul dalam satu file |
| US-04 | pengguna | memilih format (MP4/MP3) untuk sumber video | bisa pilih audio saja |
| US-05 | pengguna | melihat progres unduhan secara real-time | tahu kapan selesai |
| US-06 | pengguna | mendapat pesan error jelas jika URL tidak didukung | tidak bingung |
| US-07 | pengguna | hanya bisa mengunduh file yang saya minta, dan file di server dihapus otomatis | privasi terjaga |

---

## 6. Functional Requirements

| ID | Fitur | Deskripsi | Prioritas |
|----|-------|-----------|:---------:|
| F-01 | Input URL | Form dengan validasi URL | **P0** |
| F-02 | Deteksi tipe | Klasifikasi domain/pola → video/galeri | **P0** |
| F-03 | Routing engine | Panggil yt-dlp atau gallery-dl | **P0** |
| F-04 | Job queue | Antrean background, job ID | **P0** |
| F-05 | Progres real-time | SSE per job | **P0** |
| F-06 | Hasil unduhan | Endpoint unduh file/ZIP | **P0** |
| F-07 | TTL & cleanup | Hapus file setelah 15 menit | **P0** |
| F-08 | Pilihan format | MP4 / MP3 (audio saja) | P1 |
| F-09 | Info metadata | Judul, thumbnail, durasi | P1 |
| F-10 | Riwayat lokal | Simpan job di localStorage | P2 |
| F-11 | Rate limit | Batasi request per IP | P1 |

> **Prioritas:** **P0** = wajib ada di MVP · **P1** = sebaiknya ada · **P2** = boleh menyusul

---

## 7. Non-Functional Requirements

| Kategori | Kriteria |
|----------|----------|
| **Performa** | API menerima job < 300 ms; progres SSE < 1 detik |
| **Ketahanan** | Server tidak boleh crash saat satu unduhan gagal |
| **Keamanan** | Validasi URL, blokir SSRF (tolak localhost/IP privat), sanitasi nama file |
| **Kebersihan** | File dihapus otomatis; tidak ada penyimpanan permanen |
| **Portabilitas** | Berjalan lokal via uvicorn dan bisa di-deploy ke VPS kecil |
| **Observabilitas** | Logging terstruktur untuk setiap job |

---

## 8. Arsitektur & Tech Stack

### Stack

| Komponen | Teknologi |
|----------|-----------|
| Backend | Python 3.11+, FastAPI, Uvicorn |
| Engine | yt-dlp, gallery-dl |
| Media | FFmpeg *(wajib terinstal di sistem)* |
| Antrean | `asyncio.Queue` in-memory (MVP) → bisa upgrade ke Redis/Celery |
| Realtime | Server-Sent Events (SSE) |
| Frontend | HTML + vanilla JS + CSS *(disajikan oleh FastAPI sebagai static)* |
| Templating | Jinja2 (opsional) atau static HTML |

### Struktur Folder

```text
omnifetch/
├── app/
│   ├── main.py               # entry FastAPI
│   ├── config.py             # settings, env
│   ├── routers/
│   │   ├── download.py       # POST /api/download
│   │   ├── progress.py       # GET /api/progress/{job_id} (SSE)
│   │   └── files.py          # GET /api/file/{job_id}
│   ├── services/
│   │   ├── detector.py       # deteksi URL
│   │   ├── ytdlp_runner.py   # wrapper yt-dlp
│   │   ├── gallery_runner.py # wrapper gallery-dl
│   │   └── queue.py          # worker & job store
│   ├── models/
│   │   └── job.py            # dataclass Job
│   └── utils/
│       ├── security.py       # validasi URL, sanitasi
│       └── cleanup.py        # TTL cleanup
├── static/
│   ├── index.html
│   ├── app.js
│   └── style.css
├── downloads/                # folder sementara (gitignored)
├── requirements.txt
├── .env.example
├── AGENTS.md
└── README.md
```

---

## 9. API Design

### `POST /api/download`

**Body:**

```json
{ "url": "https://...", "format": "mp4" }
```

**Response `202 Accepted`:**

```json
{ "job_id": "uuid", "status": "queued", "type": "video" }
```

### `GET /api/progress/{job_id}` (SSE)

**Event stream:**

```text
event: progress
data: {"percent": 42.5, "speed": "1.2MB/s", "eta": "00:12"}

event: done
data: {"file_url": "/api/file/{job_id}", "filename": "video.mp4"}

event: error
data: {"message": "Unsupported URL"}
```

### `GET /api/file/{job_id}`

Mengembalikan file (atau ZIP untuk galeri) dengan `Content-Disposition: attachment`.

### `GET /api/health`

Status server & ketersediaan FFmpeg, yt-dlp, gallery-dl.

---

## 10. Alur Kerja (Flow)

```text
User tempel URL
       │
       ▼
POST /api/download
       │
       ▼
detector klasifikasi ──► Job masuk antrean
                               │
                               ▼
                    Worker ambil job → jalankan engine → parse progres
                               │
                               ▼
                    Setiap progres → publish ke SSE stream
                               │
                               ▼
                    Selesai → file tersedia di /api/file/{job_id}
                               │
                               ▼
                    Setelah TTL → file dihapus
```

---

## 11. Legal & Etika (Wajib)

- [ ] Tampilkan **disclaimer di UI**: *"Gunakan hanya untuk konten yang Anda miliki haknya atau berlisensi bebas."*
- [ ] **Jangan** implementasikan bypass DRM/login berbayar.
- [ ] Sertakan **robots/rate-limit** agar tidak membebani platform.
- [ ] Sediakan halaman **Terms of Use** singkat.
- [ ] Hormati **yt-dlp/gallery-dl ToS** dan lisensi masing-masing.

---

## 12. Roadmap

| Fase | Isi | Estimasi |
|:----:|-----|:--------:|
| **Fase 0** | Scaffold project, health check, static UI kosong | 0.5 hari |
| **Fase 1** | Detector + yt-dlp untuk 1 URL video, unduhan sinkron | 1 hari |
| **Fase 2** | Antrean + SSE progres + endpoint file | 1–2 hari |
| **Fase 3** | Integrasi gallery-dl + ZIP galeri | 1 hari |
| **Fase 4** | Pilihan format MP3, metadata, rate limit, cleanup TTL | 1–2 hari |
| **Fase 5** | Polish UI, error handling, dokumentasi | 1 hari |

---

## 13. Acceptance Criteria (MVP)

- [ ] `POST /api/download` menerima URL YouTube, TikTok, X, Reddit, Imgur → job dibuat.
- [ ] Progres SSE ter-update minimal 2x per detik saat unduhan berjalan.
- [ ] File hasil bisa diunduh dari browser.
- [ ] Galeri multi-gambar menghasilkan satu file ZIP.
- [ ] URL tidak didukung → error informatif, bukan crash.
- [ ] File di server terhapus otomatis setelah 15 menit.
- [ ] `GET /api/health` mengembalikan status dependency.
- [ ] Tidak ada file sementara yang tertinggal setelah TTL.

---

## 14. Risiko & Mitigasi

| Risiko | Mitigasi |
|--------|----------|
| Platform memblokir server | Gunakan cookie sesi, rate limit, atau self-host di IP residensial |
| yt-dlp/gallery-dl sering update | Pin versi + auto-update berkala |
| SSRF via URL jahat | Whitelist skema (http/https), tolak IP privat/localhost |
| Storage penuh | TTL cleanup + kuota per IP |
| Legal takedown | Disclaimer, rate limit, tidak untuk komersial |
