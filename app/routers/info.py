"""POST /api/info — preview detail media saat URL ditempel (tanpa mengunduh)."""
import asyncio

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from ..services.detector import detect
from ..services.metadata import fetch_info
from ..utils.ratelimit import rate_limit
from ..utils.security import InvalidURLError, validate_url

router = APIRouter()

# Preview dipanggil otomatis tiap URL baru → boleh lebih longgar daripada unduhan
_INFO_LIMIT = 30


class InfoRequest(BaseModel):
    url: str


@router.post("/api/info")
async def info(body: InfoRequest, request: Request) -> dict:
    client = request.client.host if request.client else "unknown"
    rate_limit(f"info:{client}", _INFO_LIMIT)
    try:
        url = validate_url(body.url)
    except InvalidURLError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        return await asyncio.to_thread(fetch_info, url, detect(url))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
