# AGENTS.md — Panduan untuk Agent Berikutnya

Proyek **MHUEHEHE**: web app downloader multimedia (video/audio via yt-dlp, galeri via gallery-dl).
Status: **Fase 0–5 PRD selesai** (fase inilah yang dikerjakan terakhir: galeri, kualitas, polish).

## Menjalankan

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload     # buka http://localhost:8000
python -m compileall app          # cek syntax cepat
```

Prasyarat sistem: Python 3.11+, FFmpeg di PATH, Node.js di PATH (JS runtime yt-dlp — tanpa node, ekstraksi YouTube gagal `No video formats found`; yt-dlp-ejs ada di requirements).

## YouTube & cookies

YouTube butuh cookies login (akun bersama untuk semua pengunjung) yang disimpan sebagai Render Secret File
`/etc/secrets/youtube-cookies.txt` (di-copy ke `DOWNLOAD_DIR` karena path secrets read-only, tapi yt-dlp menulis balik file cookies).
Cek jumlah baris via `GET /api/health` → field `cookies`.
Kalau YouTube balas `Sign in to confirm you're not a bot` padahal `cookies > 0` → cookies sudah mati/dirotasi Google:
login ulang di Firefox (tutup total setelahnya), export cookies.txt (ekstensi, filter youtube/google saja), tempel ke Render Secret File → Save and deploy.

## Reddit & Pixiv — butuh kredensial akun (Render Secret Files)

> **STATUS: dilewati** (keputusan user, Des 2026) — tanpa secret file, kode di bawah dormant/perilaku lama.
> Reddit & Pixiv memang tidak diuji & tidak ditampilkan di UI. Aktifkan hanya bila user menyediakan kredensial.

Reddit memblokir API anonim ("You've been blocked by network security" / `Account authentication is required`)
dari IP mana pun, dan Pixiv minta OAuth refresh-token — keduanya hanya jalan dengan kredensial akun sendiri:

- **Reddit**: export cookies.txt dari Firefox (login reddit.com, ekstensi yang sama seperti YouTube)
  → Render Secret File `reddit-cookies.txt`. gallery-dl menerima via `--cookies` (hanya MEMBACA, tidak ditulis balik).
- **Pixiv**: jalankan `python -m gallery_dl oauth:pixiv` (buka browser → login → salin `code` dari
  Network tab DevTools dalam 30 detik) → token `refresh-token` yang tercetak
  → Render Secret File `pixiv-refresh-token.txt`. Diteruskan sebagai `-o extractor.pixiv.refresh-token=...`.

Cek di `GET /api/health` → field `reddit_cookies` (jumlah baris) dan `pixiv_token` (bool).
Argumen dibangun oleh `gallery_credentials(url)` di `services/gallery_runner.py` — selalu per-domain
supaya cookie Reddit tidak bocor ke permintaan galeri lain. Tanpa kedua file, perilaku lama tanpa login.

## Hasil uji platform di Render (Des 2026)

- **Jalan penuh** (info + unduh + file): YouTube, Instagram, TikTok, X, Facebook, Pinterest (pin),
  Tumblr, ArtStation, Imgur.
- **Gagal karena pihak ketiga** (bukan kode kita, jangan diulang ujinya): Flickr & DeviantArt
  (bug/rate-limit API gallery-dl), Reddit & Pixiv (dilewati, lihat seksi di atas).
- **Tidak didukung extractor mana pun**: Threads, SnackVideo, Likee (extractor yt-dlp rusak).
- Contoh URL kerja ada di tombol "Kompatibel dengan:" `static/index.html`.
  Pin Pinterest lama cepat mati (`NotFoundError`) — pakai pin baru bila perlu.

## Struktur

```text
app/
├── main.py                 # entry FastAPI, logging format, lifespan (worker + cleanup), mount static
├── config.py               # baca .env manual → DOWNLOAD_DIR, TTL, MAX_SIZE, RATE_LIMIT, SSE_IDLE_TIMEOUT
├── routers/
│   ├── download.py         # POST /api/download (rate limit per IP → validasi → antrekan)
│   ├── info.py             # POST /api/info → preview detail (rate limit terpisah, tanpa unduh)
│   ├── progress.py         # GET /api/progress/{job_id} → SSE
│   ├── files.py            # GET /api/file/{job_id}?i=N → file (galeri: index per gambar)
│   ├── history.py          # GET /api/history → 10 terakhir; DELETE → hapus semua
│   └── health.py           # GET /api/health
├── services/
│   ├── detector.py         # URL → "video" | "gallery" (default "video"; v.redd.it → video)
│   ├── ytdlp_runner.py     # library yt_dlp + progress_hook + extract_info (meta) di thread
│   ├── gallery_runner.py   # subprocess gallery-dl (Popen + poll jumlah file) → daftar gambar (tanpa zip)
│   ├── metadata.py         # fetch_info: yt-dlp extract_info / gallery-dl -J → metadata preview
│   ├── history.py          # riwayat SQLite (add_record / list_recent / clear_all, stdlib sqlite3)
│   └── queue.py            # JOB_QUEUE, JOBS, EVENTS, worker loop, publish event
├── models/job.py           # dataclass Job (field: files list[Path], meta dict)
└── utils/
    ├── security.py         # validate_url (anti-SSRF), sanitize_filename
    ├── ratelimit.py        # rate_limit(key, limit) — dipakai router download & info
    └── cleanup.py          # hapus file/job lewat TTL (loop tiap 60 detik)
static/                     # index.html, app.js, style.css (vanilla JS, tanpa build step)
downloads/                  # file sementara per job (folder = job_id), gitignored
```

## Alur data

1. `POST /api/download` → rate limit → `validate_url` → `detect` → `create_job` → `JOB_QUEUE.put` → `202 {job_id}`.
2. `POST /api/info` → rate limit terpisah (30/menit) → `validate_url` → `asyncio.to_thread(fetch_info)`
   → metadata preview tanpa mengunduh (yt-dlp `extract_info(download=False)` / gallery-dl `-J --dump-json`).
3. `worker()` (task di lifespan) ambil job → `asyncio.to_thread(runner, job, publisher)`.
4. Runner memanggil `publish(event, data)`; dari thread aman lewat `loop.call_soon_threadsafe`.
5. Event masuk `EVENTS[job_id]` (buffer max 1000, terlama dibuang) → dibaca SSE.
6. Selesai → `job.files` diatur (video: 1 Path; galeri: banyak Path) → event `done` (dengan `files` + `meta`)
   → file di `/api/file/{job_id}?i=N`.
   Job `done` juga dicatat ke SQLite `history.db` (judul, URL, tipe, waktu) — gagal mencatat
   riwayat hanya jadi warning, tidak menggagalkan job.
7. `cleanup_loop()` hapus folder job + record setelah `FILE_TTL_SECONDS`.

## Skema event SSE

Format per baris: `event: <nama>\ndata: <json>\n\n`.

| Event | Data |
|-------|------|
| `progress` | `percent`, `speed`, `eta`, `status?` — untuk galeri juga `images` (jumlah file terunduh; `percent` tetap 0 karena total tak diketahui, jadi `images` yang dilaporkan) |
| `done` | `file_url`, `files` (`["/api/file/{id}?i=N", ...]`), `filename`, `meta` — meta video: `{title, duration (detik), thumbnail}`; meta galeri: `{images}` |
| `error` | `message` (Bahasa Indonesia) |

Timeout tanpa aktivitas: `SSE_IDLE_TIMEOUT` (300 detik) → kirim `error` lalu tutup stream.

## Konvensi kode

- **Engine blocking tidak boleh menyentuh event loop** → selalu `asyncio.to_thread`.
- `publish` dari thread runner wajib lewat `_thread_publisher` (lihat `services/queue.py`).
- Error jangan pernah membunuh worker: tangkap di `_process`, set `job.status = "error"`, publish `error`.
- Logging stdlib (tanpa loguru): format `%(asctime)s %(levelname)s %(name)s %(message)s`,
  pesan **key=value** contoh `job=<id> status=done file=<nama>`. Logger per modul: `mhuehehe.*`.
- Metadata hasil unduhan ditulis ke `job.meta` oleh runner, dibawa event `done` oleh queue.
- Batas ukuran dicek 3 lapis: hook yt-dlp (hentikan unduhan), poll loop gallery-dl (kill subprocess), dan worker (cek akhir).
- UI: tema dark/light via class `dark` di `<body>` (darkMode: 'class') + `localStorage.theme`; jangan hardcode warna di luar CSS variable.
- Tambah dependency hanya dengan alasan kuat; daftar `requirements.txt` final untuk fase ini.
- Jangan pernah menambah bypass DRM / login / konten privat.
- Nama file output selalu lewat `sanitize_filename`.

## Setelah mengubah kode

```bash
python -m compileall app
uvicorn app.main:app   # lalu uji: POST /api/download → GET /api/progress/{id} → GET /api/file/{id}
```

Uji manual berguna: URL YouTube (MP4 & MP3), URL galeri `https://imgur.com/21yMxCS`
(harus muncul `images` di progress + `meta.images` di done), URL `http://127.0.0.1/x` (harus 400),
11 POST cepat (harus 429 pada ke-11), dan `POST /api/info` (harus balas metadata tanpa file baru).
