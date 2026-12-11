"""GET /api/health — status server & ketersediaan dependency."""
import importlib.util
import shutil
import sys

from fastapi import APIRouter

from ..services.gallery_runner import find_gallery_dl

router = APIRouter()


@router.get("/api/health")
@router.get("/health")  # alias: prober lokal memanggil /health tanpa prefix /api
async def health() -> dict:
    return {
        "status": "ok",
        "python": sys.version.split()[0],
        "ffmpeg": shutil.which("ffmpeg") is not None,
        "yt_dlp": importlib.util.find_spec("yt_dlp") is not None,
        "gallery_dl": find_gallery_dl() is not None,
    }
