"""Runner gallery-dl via subprocess, output ke folder per-job (tanpa zip)."""
import logging
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from ..config import DOWNLOAD_DIR, MAX_FILE_SIZE_MB, PIXIV_REFRESH_TOKEN, REDDIT_COOKIES_FILE
from ..models.job import Job

log = logging.getLogger("mhuehehe.gallery")

DOWNLOAD_TIMEOUT = 3600  # detik
POLL_INTERVAL = 1.0  # detik antar cek jumlah file


def find_gallery_dl() -> str | None:
    """Cari binary gallery-dl di PATH atau di folder Scripts Python ini."""
    exe = shutil.which("gallery-dl")
    if exe:
        return exe
    for name in ("gallery-dl.exe", "gallery-dl"):
        candidate = Path(sys.executable).parent / name
        if candidate.exists():
            return str(candidate)
    return None


def _list_files(job_dir: Path) -> list[Path]:
    return sorted(
        (p for p in job_dir.rglob("*") if p.is_file() and p.suffix.lower() != ".zip"),
        key=lambda p: p.as_posix().lower(),
    )


def gallery_credentials(url: str) -> list[str]:
    """Argumen kredensial gallery-dl sesuai domain URL — cookie/token jangan bocor ke domain lain."""
    u = url.lower()
    args: list[str] = []
    if REDDIT_COOKIES_FILE and ("reddit.com" in u or "redd.it" in u):
        args += ["--cookies", str(REDDIT_COOKIES_FILE)]
    if PIXIV_REFRESH_TOKEN and "pixiv.net" in u:
        args += ["-o", f"extractor.pixiv.refresh-token={PIXIV_REFRESH_TOKEN}"]
    return args


def run(job: Job, publish) -> list[Path]:
    exe = find_gallery_dl()
    if not exe:
        raise RuntimeError("gallery-dl tidak ditemukan di sistem")
    job_dir = DOWNLOAD_DIR / job.id
    job_dir.mkdir(parents=True, exist_ok=True)
    publish("progress", {"percent": 0.0, "speed": "", "eta": "", "images": 0})

    cmd = [exe, "-o", f"base-directory={job_dir}", *gallery_credentials(job.url), job.url]
    log.info("job=%s engine=gallery-dl url=%s", job.id, job.url)
    proc = subprocess.Popen(
        cmd,
        cwd=job_dir,  # jaring pengaman: tetap tulis ke folder job
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    lines: list[str] = []

    def drain() -> None:
        for line in proc.stdout:
            line = line.rstrip()
            lines.append(line)
            log.info("job=%s gallery-dl: %s", job.id, line)

    threading.Thread(target=drain, daemon=True).start()

    size_limit = MAX_FILE_SIZE_MB * 1024 * 1024
    deadline = time.monotonic() + DOWNLOAD_TIMEOUT
    seen = 0
    while proc.poll() is None:
        if time.monotonic() > deadline:
            proc.kill()
            raise RuntimeError(f"gallery-dl timeout {DOWNLOAD_TIMEOUT} detik")
        files = _list_files(job_dir)
        size = sum(f.stat().st_size for f in files)
        if size > size_limit:
            proc.kill()
            raise RuntimeError(f"Ukuran galeri melebihi batas {MAX_FILE_SIZE_MB} MB")
        if len(files) != seen:
            seen = len(files)
            # total tak diketahui → percent tetap 0, jumlah gambar yang dilaporkan
            publish("progress", {"percent": 0.0, "speed": "", "eta": "", "images": seen})
        time.sleep(POLL_INTERVAL)

    if proc.returncode != 0:
        detail = " | ".join(lines[-3:]) if lines else "galat tak dikenal"
        raise RuntimeError(f"gallery-dl gagal: {detail}")

    files = _list_files(job_dir)
    if not files:
        raise RuntimeError("gallery-dl tidak menghasilkan file")

    job.meta = {"images": len(files)}
    publish("progress", {"percent": 100.0, "speed": "", "eta": "", "images": len(files)})
    # Tanpa zip: tiap gambar disajikan sendiri via /api/file/{job_id}?i=N
    log.info("job=%s gallery-dl selesai images=%d", job.id, len(files))
    return files
