"""GET /api/history — 10 unduhan terakhir. DELETE /api/history — hapus semua."""
from fastapi import APIRouter

from ..services.history import clear_all, list_recent

router = APIRouter()


@router.get("/api/history")
async def history() -> list[dict]:
    return list_recent(10)


@router.delete("/api/history")
async def clear_history() -> dict:
    return {"deleted": clear_all()}
