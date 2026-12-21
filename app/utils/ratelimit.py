"""Rate limit sederhana per IP (jendela 60 detik) — dipakai router download & info."""
import time

from fastapi import HTTPException

_WINDOW = 60.0
_HITS: dict[str, list[float]] = {}


def rate_limit(key: str, limit: int) -> None:
    now = time.monotonic()
    hits = [t for t in _HITS.get(key, ()) if now - t < _WINDOW]
    if len(hits) >= limit:
        raise HTTPException(status_code=429, detail="Terlalu banyak permintaan, coba lagi nanti")
    hits.append(now)
    _HITS[key] = hits
    if len(_HITS) > 500:  # buang IP yang sudah lewat jendela
        for stale in [k for k, v in _HITS.items() if now - v[-1] >= _WINDOW]:
            _HITS.pop(stale, None)
