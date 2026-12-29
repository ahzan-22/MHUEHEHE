"""Runner yt-dlp memakai library (bukan subprocess), dengan progress_hook."""
from pathlib import Path

from ..config import DOWNLOAD_DIR, MAX_FILE_SIZE_MB, YTDLP_COOKIES_FILE
from ..models.job import Job


def _fmt_speed(value) -> str:
    if not value:
        return ""
    value = float(value)
    for unit in ("B/s", "KB/s", "MB/s", "GB/s"):
        if value < 1024:
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} TB/s"


def _fmt_eta(value) -> str:
    if value is None:
        return ""
    seconds = int(value)
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def run(job: Job, publish) -> Path:
    """Unduh video/audio. `publish(event, data)` dipanggil dari thread worker."""
    import yt_dlp

    job_dir = DOWNLOAD_DIR / job.id
    job_dir.mkdir(parents=True, exist_ok=True)
    size_limit = MAX_FILE_SIZE_MB * 1024 * 1024

    def hook(d: dict) -> None:
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            done = d.get("downloaded_bytes") or 0
            if done > size_limit or total > size_limit:
                # exception di hook menggagalkan unduhan; cek ulang tetap ada di worker
                raise RuntimeError(f"Ukuran file melebihi batas {MAX_FILE_SIZE_MB} MB")
            percent = round(done * 100 / total, 1) if total else 0.0
            job.percent = percent
            job.speed = _fmt_speed(d.get("speed"))
            job.eta = _fmt_eta(d.get("eta"))
            publish("progress", {"percent": percent, "speed": job.speed, "eta": job.eta})
        elif d.get("status") == "finished":
            job.percent = 100.0
            publish("progress", {"percent": 100.0, "speed": "", "eta": ""})

    opts: dict = {
        "outtmpl": str(job_dir / "%(title)s.%(ext)s"),
        "progress_hooks": [hook],
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        # n-sig butuh JS runtime; default hanya deno (tidak terpasang) → node ikut diaktifkan
        "js_runtimes": {"deno": {}, "node": {}},
    }
    if YTDLP_COOKIES_FILE:
        opts["cookiefile"] = str(YTDLP_COOKIES_FILE)
    if "instagram.com" in job.url.lower():
        # Instagram 429 ke IP datacenter — tiru sidik jari TLS Chrome (curl_cffi)
        from yt_dlp.networking.impersonate import ImpersonateTarget

        opts["impersonate"] = ImpersonateTarget.from_str("chrome")
    if job.format == "mp3":
        # = CLI: -f bestaudio/best -x --audio-format mp3 --audio-quality 192
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}
        ]
    else:
        # h264 (avc1) diprioritaskan: Windows/QuickTime tidak punya dekoder AV1/VP9.
        #shortcut: resolusi terbatas sampai yang tersedia avc1 (biasanya 1080p) — upgrade: re-encode AV1→h264 kalau butuh 4K
        opts["format"] = (
            "bv*[vcodec^=avc1]+ba[ext=m4a]/"
            "bv*[ext=mp4][vcodec^=avc1]+ba/"
            "b[ext=mp4]/b"
        )
        opts["merge_output_format"] = "mp4"

    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(job.url, download=True)
    if isinstance(info, dict) and info.get("_type") == "playlist":
        entries = [e for e in (info.get("entries") or []) if e]
        if entries:
            info = entries[0]
    if isinstance(info, dict):
        job.meta = {
            "title": info.get("title"),
            "duration": info.get("duration"),
            "thumbnail": info.get("thumbnail"),
        }

    files = [
        p
        for p in job_dir.rglob("*")
        if p.is_file() and p.suffix.lower() not in (".part", ".ytdl", ".json")
    ]
    if not files:
        raise RuntimeError("yt-dlp tidak menghasilkan file")
    # File terbesar = hasil akhir (bukan sisa potongan merge)
    return max(files, key=lambda p: p.stat().st_size)
