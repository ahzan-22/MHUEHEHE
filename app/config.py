"""Pengaturan aplikasi dari environment (.env dibaca manual, tanpa dependency tambahan)."""
import os
from pathlib import Path

_env_file = Path(__file__).resolve().parent.parent / ".env"
if _env_file.exists():
    for line in _env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


def _int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


DOWNLOAD_DIR = Path(os.environ.get("DOWNLOAD_DIR", "./downloads")).resolve()
FILE_TTL_SECONDS = _int("FILE_TTL_SECONDS", 900)
MAX_FILE_SIZE_MB = _int("MAX_FILE_SIZE_MB", 500)
RATE_LIMIT_PER_MIN = _int("RATE_LIMIT_PER_MIN", 10)
SSE_IDLE_TIMEOUT = 300  # 5 menit tanpa aktivitas → tutup stream SSE

DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
