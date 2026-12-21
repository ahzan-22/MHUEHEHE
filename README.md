# MHUEHEHE — Multimedia Downloader

Web app untuk mengunduh media dari satu input URL:

- **yt-dlp** → video & audio (MP4 / MP3 192 kbps)
- **gallery-dl** → galeri gambar (Reddit, Imgur, Pixiv, DeviantArt, Pinterest, Flickr, dll.) → gambar satu per satu (tanpa ZIP)

Progres berjalan di background (antrean `asyncio.Queue`) dan disiarkan real-time lewat **SSE**.

## Fitur

| Fitur | Keterangan |
|-------|-----------|
| Deteksi tipe URL | Klasifikasi domain → `video` (yt-dlp) atau `gallery` (gallery-dl); `v.redd.it` tetap video |
| Preview detail | Saat URL ditempel: judul, akun/kanal, durasi, kualitas, jumlah gambar, estimasi ukuran, thumbnail — tanpa mengunduh |
| Pilihan format | MP4 (video merge) atau MP3 (audio-only, 192 kbps) |
| Progres real-time | SSE: persen, speed, ETA, dan jumlah gambar untuk galeri |
| Metadata | Judul, durasi, thumbnail (video) dan jumlah gambar (galeri) di event `done` |
| Galeri → gambar langsung | Tiap gambar diunduh sendiri (`?i=N`), tidak dibungkus ZIP |
| Antrean in-memory | Worker serial, error satu job tidak mematikan server |
| Rate limit | Unduh 10 request/menit, info 30/menit per IP (429 saat lewat) |
| Batas ukuran | Job dihentikan bila melebihi `MAX_FILE_SIZE_MB` (default 500 MB) |
| TTL cleanup | File & job dihapus otomatis setelah `FILE_TTL_SECONDS` (default 15 menit) |
| Riwayat | 10 unduhan terakhir tersimpan di SQLite (`history.db`) dan tampil di bawah UI |
| Anti-SSRF | Hanya `http`/`https`; localhost, IP privat, dan domain privat ditolak |
| UI | Dark/light mode (disimpan di localStorage), loading state, error jelas |

## Prasyarat

- Python 3.11+
- **FFmpeg** terinstal di sistem (wajib untuk merge MP4 dan konversi MP3)
- `yt-dlp` dan `gallery-dl` ikut terpasang lewat `requirements.txt`

## Cara Menjalankan (development)

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Buka <http://localhost:8000>.

Salin `.env.example` ke `.env` bila ingin mengubah pengaturan:

```bash
copy .env.example .env
```

## API

| Method | Endpoint | Deskripsi |
|--------|----------|-----------|
| POST | `/api/download` | Body `{"url": "...", "format": "mp4"\|"mp3"}` → `202 {job_id, status, type}` |
| POST | `/api/info` | Body `{"url": "..."}` → metadata preview (judul, akun, durasi, estimasi ukuran, thumbnail) tanpa mengunduh |
| GET | `/api/progress/{job_id}` | SSE: event `progress`, `done`, `error` (timeout 5 menit) |
| GET | `/api/file/{job_id}?i=N` | Unduh hasil (video: `i=0`/tanpa `i`; galeri: `i` per gambar, tanpa ZIP) |
| GET | `/api/history` | 10 unduhan terakhir (SQLite: judul, tanggal, tipe, URL) |
| DELETE | `/api/history` | Hapus seluruh riwayat → `{"deleted": N}` |
| GET | `/api/health` | Cek FFmpeg, yt-dlp, gallery-dl |

Contoh event SSE:

```text
event: progress
data: {"percent": 42.5, "speed": "1.2 MB/s", "eta": "00:12"}

event: progress
data: {"percent": 0.0, "speed": "", "eta": "", "images": 3}   ← galeri

event: done
data: {"file_url": "/api/file/{id}", "files": ["/api/file/{id}?i=0"],
       "filename": "video.mp4",
       "meta": {"title": "Judul", "duration": 19, "thumbnail": "https://..."}}
```

## Deploy singkat (VPS)

```bash
pip install -r requirements.txt
# pastikan ffmpeg terpasang: apt install ffmpeg (Debian/Ubuntu)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
```

Catatan:

- **`--workers 1` wajib** — antrean & status job berbasis memori in-process, tidak dibagi antar worker.
- Di balik reverse proxy (nginx/caddy), set `X-Accel-Buffering` sudah ditangani; matikan buffering proxy untuk path `/api/progress/`.
- Restart server = antrean/job hilang (fase ini in-memory; upgrade Redis/Celery ada di roadmap).
- Jangan exposable ke publik tanpa TLS (HTTPS) di depannya.

## Batasan Legal

- Gunakan **hanya untuk konten yang Anda miliki haknya atau berlisensi bebas**.
- **Tidak didukung**: bypass DRM, login berbayar, atau akses konten privat.
- Hormati ToS platform sumber dan lisensi yt-dlp/gallery-dl.
- Rate limit & TTL dibatasi agar tidak membebani platform sumber maupun server.

## Struktur

Lihat [AGENTS.md](AGENTS.md) untuk struktur folder, skema event, dan konvensi kode.
