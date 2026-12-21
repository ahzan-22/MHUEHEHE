"""GET /api/progress/{job_id} — stream SSE (progress / done / error)."""
import asyncio
import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from ..config import SSE_IDLE_TIMEOUT
from ..services.queue import EVENTS, get_job

router = APIRouter()


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.get("/api/progress/{job_id}")
async def progress(job_id: str) -> StreamingResponse:
    job = get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job tidak ditemukan")
    events = EVENTS[job_id]  # subscribe dulu agar tidak ada event yang terlewat

    async def stream():
        if job.status == "done":
            yield _sse("done", {
                "file_url": f"/api/file/{job.id}",
                "files": [f"/api/file/{job.id}?i={n}" for n in range(len(job.files))],
                "filename": job.filename,
                "meta": job.meta,
            })
            return
        if job.status == "error":
            yield _sse("error", {"message": job.error})
            return
        yield _sse("progress", {
            "percent": job.percent, "speed": job.speed, "eta": job.eta, "status": job.status,
        })
        while True:
            try:
                event, data = await asyncio.wait_for(events.get(), timeout=SSE_IDLE_TIMEOUT)
            except asyncio.TimeoutError:
                yield _sse("error", {"message": "Timeout: 5 menit tanpa aktivitas"})
                return
            yield _sse(event, data)
            if event in ("done", "error"):
                return

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
