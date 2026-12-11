"""POST /api/download — validasi, deteksi tipe, antrekan job."""
import time

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from ..config import RATE_LIMIT_PER_MIN
from ..services.detector import detect
from ..services.queue import JOB_QUEUE, create_job
from ..utils.security import InvalidURLError, validate_url

router = APIRouter()

_RATE: dict[str, list[float]] = {}
_WINDOW = 60.0


class DownloadRequest(BaseModel):
    url: str
    format: str = "mp4"  # mp4 | mp3


def _rate_limit(key: str) -> None:
    now = time.monotonic()
    hits = [t for t in _RATE.get(key, ()) if now - t < _WINDOW]
    if len(hits) >= RATE_LIMIT_PER_MIN:
        raise HTTPException(status_code=429, detail="Terlalu banyak permintaan, coba lagi nanti")
    hits.append(now)
    _RATE[key] = hits
    if len(_RATE) > 500:  # buang IP yang sudah lewat jendela
        for stale in [k for k, v in _RATE.items() if now - v[-1] >= _WINDOW]:
            _RATE.pop(stale, None)


@router.post("/api/download", status_code=202)
async def download(body: DownloadRequest, request: Request) -> dict:
    client = request.client.host if request.client else "unknown"
    _rate_limit(client)
    try:
        url = validate_url(body.url)
    except InvalidURLError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if body.format not in ("mp4", "mp3"):
        raise HTTPException(status_code=400, detail="format harus mp4 atau mp3")

    job = create_job(url, detect(url), body.format)
    await JOB_QUEUE.put(job)
    return {"job_id": job.id, "status": job.status, "type": job.type}
