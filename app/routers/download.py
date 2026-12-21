"""POST /api/download — validasi, deteksi tipe, antrekan job."""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from ..config import RATE_LIMIT_PER_MIN
from ..services.detector import detect
from ..services.queue import JOB_QUEUE, create_job
from ..utils.ratelimit import rate_limit
from ..utils.security import InvalidURLError, validate_url

router = APIRouter()


class DownloadRequest(BaseModel):
    url: str
    format: str = "mp4"  # mp4 | mp3


@router.post("/api/download", status_code=202)
async def download(body: DownloadRequest, request: Request) -> dict:
    client = request.client.host if request.client else "unknown"
    # namespace terpisah dari /api/info agar bucket unduhan tidak tergerus preview
    rate_limit(f"download:{client}", RATE_LIMIT_PER_MIN)
    try:
        url = validate_url(body.url)
    except InvalidURLError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if body.format not in ("mp4", "mp3"):
        raise HTTPException(status_code=400, detail="format harus mp4 atau mp3")

    job = create_job(url, detect(url), body.format)
    await JOB_QUEUE.put(job)
    return {"job_id": job.id, "status": job.status, "type": job.type}
