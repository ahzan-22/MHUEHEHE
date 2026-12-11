"""Hapus file/job yang lewat TTL agar tidak ada sisa di server."""
import asyncio
import logging
import shutil
import time

from ..config import DOWNLOAD_DIR, FILE_TTL_SECONDS
from ..services.queue import EVENTS, JOBS

log = logging.getLogger("mhuehehe.cleanup")
SWEEP_INTERVAL = 60  # detik


async def cleanup_loop() -> None:
    while True:
        await asyncio.sleep(SWEEP_INTERVAL)
        try:
            _sweep()
        except Exception:
            log.exception("cleanup gagal")


def _sweep() -> None:
    now = time.time()
    for job_id, job in list(JOBS.items()):
        # jangan sentuh job yang masih antre/berjalan
        if job.status in ("queued", "running"):
            continue
        if now - job.created_at < FILE_TTL_SECONDS:
            continue
        shutil.rmtree(DOWNLOAD_DIR / job_id, ignore_errors=True)
        JOBS.pop(job_id, None)
        EVENTS.pop(job_id, None)
    # folder yatim (tanpa record job) juga dibersihkan
    for entry in DOWNLOAD_DIR.iterdir():
        if entry.is_dir() and now - entry.stat().st_mtime > FILE_TTL_SECONDS:
            shutil.rmtree(entry, ignore_errors=True)
