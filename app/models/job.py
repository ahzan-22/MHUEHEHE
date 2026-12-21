"""Model Job: satu unduhan yang diantrekan."""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Job:
    url: str
    type: str  # "video" | "gallery"
    format: str = "mp4"  # "mp4" | "mp3"
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    status: str = "queued"  # queued | running | done | error
    percent: float = 0.0
    speed: str = ""
    eta: str = ""
    filename: str = ""
    files: list[Path] = field(default_factory=list)  # hasil akhir: 1 file (video) atau banyak (galeri)
    error: str = ""
    meta: dict = field(default_factory=dict)  # title/duration/thumbnail (video) atau images (galeri)
    created_at: float = field(default_factory=time.time)

    def snapshot(self) -> dict:
        return {
            "job_id": self.id,
            "status": self.status,
            "type": self.type,
            "format": self.format,
            "percent": self.percent,
            "speed": self.speed,
            "eta": self.eta,
            "filename": self.filename,
            "error": self.error,
        }
