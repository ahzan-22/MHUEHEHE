"""GET /api/file/{job_id} — kirim hasil unduhan (galeri: ?i=N per gambar)."""
import mimetypes

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from ..services.queue import get_job

router = APIRouter()


@router.get("/api/file/{job_id}")
async def get_file(job_id: str, i: int = 0) -> FileResponse:
    job = get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job tidak ditemukan")
    if job.status != "done" or not job.files:
        raise HTTPException(status_code=409, detail="File belum tersedia")
    if not 0 <= i < len(job.files):
        raise HTTPException(status_code=404, detail="Index di luar jangkauan")
    path = job.files[i]
    if not path.exists():
        raise HTTPException(status_code=410, detail="File sudah dihapus (lewat TTL)")
    media_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return FileResponse(path, media_type=media_type, filename=path.name)
