"""GET /api/file/{job_id} — kirim hasil unduhan (ZIP untuk galeri)."""
import mimetypes

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from ..services.queue import get_job

router = APIRouter()


@router.get("/api/file/{job_id}")
async def get_file(job_id: str) -> FileResponse:
    job = get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job tidak ditemukan")
    if job.status != "done" or job.path is None:
        raise HTTPException(status_code=409, detail="File belum tersedia")
    if not job.path.exists():
        raise HTTPException(status_code=410, detail="File sudah dihapus (lewat TTL)")
    media_type = mimetypes.guess_type(job.path.name)[0] or "application/octet-stream"
    return FileResponse(job.path, media_type=media_type, filename=job.filename)
