"""Antrean job in-memory: store, event per-job untuk SSE, dan worker loop."""
import asyncio
import logging

from ..config import MAX_FILE_SIZE_MB
from ..models.job import Job
from ..utils.security import sanitize_filename
from . import gallery_runner, ytdlp_runner
from .history import add_record
log = logging.getLogger("mhuehehe.queue")

JOB_QUEUE: asyncio.Queue[Job] = asyncio.Queue()
JOBS: dict[str, Job] = {}
EVENTS: dict[str, asyncio.Queue[tuple[str, dict]]] = {}

_EVENT_BUFFER = 1000  # batas event per job agar memori tetap terkendali


def create_job(url: str, type_: str, format_: str) -> Job:
    job = Job(url=url, type=type_, format=format_)
    JOBS[job.id] = job
    EVENTS[job.id] = asyncio.Queue(maxsize=_EVENT_BUFFER)
    return job


def get_job(job_id: str) -> Job | None:
    return JOBS.get(job_id)


def publish(job_id: str, event: str, data: dict) -> None:
    q = EVENTS.get(job_id)
    if q is None:
        return
    if q.full():
        try:
            q.get_nowait()  # buang event terlama; progres terbaru lebih berguna
        except asyncio.QueueEmpty:
            pass
    try:
        q.put_nowait((event, data))
    except asyncio.QueueFull:
        pass


async def worker() -> None:
    """Loop tak terbatas: ambil job, jalankan engine, publish hasil."""
    while True:
        job = await JOB_QUEUE.get()
        try:
            await _process(job)
        except Exception:
            log.exception("job=%s status=crash", job.id)
        finally:
            JOB_QUEUE.task_done()


async def _process(job: Job) -> None:
    job.status = "running"
    log.info("job=%s status=running type=%s format=%s", job.id, job.type, job.format)
    publish(job.id, "progress", {"percent": 0.0, "speed": "", "eta": "", "status": "running"})
    loop = asyncio.get_running_loop()
    runner = ytdlp_runner.run if job.type == "video" else gallery_runner.run
    try:
        # Engine blocking dijalankan di thread agar event loop tetap responsif
        result = await asyncio.to_thread(runner, job, _thread_publisher(loop, job.id))
        # video → Path tunggal; galeri → daftar Path (tanpa zip)
        files = result if isinstance(result, list) else [result]
        total = sum(f.stat().st_size for f in files)
        if total > MAX_FILE_SIZE_MB * 1024 * 1024:
            for f in files:
                f.unlink(missing_ok=True)
            raise RuntimeError(f"Ukuran file melebihi batas {MAX_FILE_SIZE_MB} MB")
        job.files = files
        # nama untuk riwayat: video = judul file, galeri = jumlah gambar
        job.filename = (
            f"Galeri ({len(files)} gambar)" if job.type == "gallery"
            else sanitize_filename(files[0].name)
        )
        job.percent = 100.0
        job.status = "done"
        log.info("job=%s status=done files=%d", job.id, len(files))
        publish(job.id, "done", {
            "file_url": f"/api/file/{job.id}",
            "files": [f"/api/file/{job.id}?i={n}" for n in range(len(files))],
            "filename": job.filename,
            "meta": job.meta,
        })
        # riwayat sekunder: kegagalan mencatat tidak boleh menggagalkan job sukses
        try:
            add_record(job.meta.get("title") or job.filename, job.url, job.type)
        except Exception:
            log.warning("job=%s status=riwayat-gagal", job.id, exc_info=True)
    except Exception as exc:
        job.status = "error"
        job.error = str(exc) or exc.__class__.__name__
        log.warning("job=%s status=error message=%s", job.id, job.error)
        publish(job.id, "error", {"message": job.error})


def _thread_publisher(loop: asyncio.AbstractEventLoop, job_id: str):
    """publish() dipanggil dari thread runner → amankan lewat call_soon_threadsafe."""
    def publish_from_thread(event: str, data: dict) -> None:
        loop.call_soon_threadsafe(publish, job_id, event, data)

    return publish_from_thread
