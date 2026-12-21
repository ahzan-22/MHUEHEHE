"""Riwayat unduhan — SQLite (tabel tunggal, stdlib sqlite3)."""
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

# history.db di root project; sudah masuk .gitignore
DB_PATH = Path(__file__).resolve().parent.parent.parent / "history.db"

_COLUMNS = ("id", "title", "url", "type", "created_at")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    type TEXT NOT NULL,
    created_at TEXT NOT NULL
)
"""


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(_SCHEMA)  # idempotent, murah, urutan inisialisasi jadi tidak masalah
    return conn


def add_record(title: str, url: str, type_: str) -> None:
    created_at = datetime.now().astimezone().isoformat(timespec="seconds")
    with closing(_connect()) as conn:
        conn.execute(
            "INSERT INTO history (title, url, type, created_at) VALUES (?, ?, ?, ?)",
            (title or "(tanpa judul)", url, type_, created_at),
        )
        conn.commit()


def list_recent(limit: int = 10) -> list[dict]:
    with closing(_connect()) as conn:
        rows = conn.execute(
            "SELECT id, title, url, type, created_at FROM history "
            "ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(zip(_COLUMNS, row)) for row in rows]


def clear_all() -> int:
    """Buang seluruh riwayat. Mengembalikan jumlah baris yang terhapus."""
    with closing(_connect()) as conn:
        cur = conn.execute("DELETE FROM history")
        conn.commit()
        return cur.rowcount
