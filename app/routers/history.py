"""GET /api/history — 10 unduhan terakhir."""
from fastapi import APIRouter

from ..services.history import list_recent

router = APIRouter()


@router.get("/api/history")
async def history() -> list[dict]:
    return list_recent(10)
