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

# Opsional: file cookies Netscape. YouTube menandai IP server sebagai bot
# ("Sign in to confirm you're not a bot") — tanpa cookies, unduhan YouTube gagal
# di hosting cloud. File tidak ada (mis. di lokal) → None → perilaku lama tanpa cookies.
_cookies = Path(os.environ.get("YTDLP_COOKIES_FILE", "/etc/secrets/youtube-cookies.txt"))

DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

# /etc/secrets di Render hanya-baca, tapi yt-dlp MENULIS BALIK file cookies saat
# selesai (Errno 30 Read-only file system) → salin dulu ke lokasi yang bisa ditulis.
# Gagal salin dibiarkan None supaya tetap jalan tanpa cookies.
YTDLP_COOKIES_FILE = None
if _cookies.is_file():
    _writable = DOWNLOAD_DIR / "youtube-cookies.txt"
    try:
        _writable.write_bytes(_cookies.read_bytes())
        YTDLP_COOKIES_FILE = _writable
    except OSError:
        pass

# Reddit & Pixiv juga butuh login akun sendiri (Reddit memblokir API anonim,
# Pixiv minta refresh-token OAuth). gallery-dl hanya MEMBACA kedua berkas ini
# (tidak ada save di kode) → boleh langsung dari /etc/secrets tanpa disalin.
REDDIT_COOKIES_FILE = None
_reddit = Path(os.environ.get("REDDIT_COOKIES_FILE", "/etc/secrets/reddit-cookies.txt"))
if _reddit.is_file():
    REDDIT_COOKIES_FILE = _reddit

PIXIV_REFRESH_TOKEN = None
_pixiv = Path(os.environ.get("PIXIV_REFRESH_TOKEN_FILE", "/etc/secrets/pixiv-refresh-token.txt"))
if _pixiv.is_file():
    try:
        PIXIV_REFRESH_TOKEN = _pixiv.read_text(encoding="utf-8").strip() or None
    except OSError:
        pass
