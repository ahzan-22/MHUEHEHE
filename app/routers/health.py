"""GET /api/health — status server & ketersediaan dependency."""
import importlib.util
import shutil
import sys

from fastapi import APIRouter

from ..config import PIXIV_REFRESH_TOKEN, REDDIT_COOKIES_FILE, YTDLP_COOKIES_FILE
from ..services.gallery_runner import find_gallery_dl

router = APIRouter()


def _cookie_rows(path) -> int:
    """Jumlah baris cookie di file (bukan isinya) — untuk tahu cookies terbaca atau tidak."""
    if not path:
        return 0
    try:
        return sum(
            1
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines()
            # 7 kolom Netscape klasik / 8 kolom bila ikut kolom httpOnly
            if line and not line.startswith("#") and len(line.split("\t")) in (7, 8)
        )
    except OSError:
        return -1  # file ada tapi tidak terbaca


@router.get("/api/health")
@router.get("/health")  # alias: prober lokal memanggil /health tanpa prefix /api
async def health() -> dict:
    return {
        "status": "ok",
        "python": sys.version.split()[0],
        "ffmpeg": shutil.which("ffmpeg") is not None,
        "node": shutil.which("node") is not None,  # JS runtime yt-dlp (n-sig)
        "yt_dlp": importlib.util.find_spec("yt_dlp") is not None,
        "gallery_dl": find_gallery_dl() is not None,
        "cookies": _cookie_rows(YTDLP_COOKIES_FILE),
        "reddit_cookies": _cookie_rows(REDDIT_COOKIES_FILE),
        "pixiv_token": PIXIV_REFRESH_TOKEN is not None,
    }
