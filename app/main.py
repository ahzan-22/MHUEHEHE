"""Entry point FastAPI: router, static, lifespan (worker + cleanup)."""
import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .routers import download, files, health, history, info, progress
from .services.queue import worker
from .utils.cleanup import cleanup_loop

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    tasks = [asyncio.create_task(worker()), asyncio.create_task(cleanup_loop())]
    yield
    for task in tasks:
        task.cancel()


app = FastAPI(title="MHUEHEHE", version="0.1", lifespan=lifespan)

app.include_router(download.router)
app.include_router(info.router)
app.include_router(progress.router)
app.include_router(files.router)
app.include_router(health.router)
app.include_router(history.router)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
