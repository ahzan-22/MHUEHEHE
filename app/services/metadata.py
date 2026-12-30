"""Preview detail unduhan tanpa mengunduh (yt-dlp extract_info / gallery-dl --dump-json)."""
import json
import subprocess

from ..config import YTDLP_COOKIES_FILE
from .gallery_runner import find_gallery_dl, gallery_credentials

_MP3_BITRATE = 192_000  # bit/s — sama dengan preferredquality di ytdlp_runner


def _fsize(f: dict, duration: int | None) -> int | None:
    """Ukuran format dalam byte: filesize langsung, atau perkiraan bitrate × durasi."""
    size = f.get("filesize") or f.get("filesize_approx")
    if size:
        return int(size)
    tbr = f.get("tbr") or f.get("abr")  # kbps
    if tbr and duration:
        return int(tbr * 1000 * duration / 8)
    return None


def _video_info(url: str) -> dict:
    import yt_dlp

    opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "skip_download": True,
        "socket_timeout": 15,
        "js_runtimes": {"deno": {}, "node": {}},  # sama dengan ytdlp_runner
    }
    if YTDLP_COOKIES_FILE:
        opts["cookiefile"] = str(YTDLP_COOKIES_FILE)
    if "instagram.com" in url.lower():
        from yt_dlp.networking.impersonate import ImpersonateTarget

        opts["impersonate"] = ImpersonateTarget.from_str("chrome")  # sama dengan ytdlp_runner
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    if isinstance(info, dict) and info.get("_type") in ("playlist", "multi_video"):
        entries = [e for e in (info.get("entries") or []) if e]
        if not entries:
            raise RuntimeError("URL tidak berisi media")
        info = entries[0]

    duration = info.get("duration")
    formats = [f for f in (info.get("formats") or []) if isinstance(f, dict)]
    vfmts = [f for f in formats if f.get("vcodec") not in (None, "none")]
    # pilih avc1 (h264) agar estimasi cocok dengan hasil unduhan ytdlp_runner
    avc = [f for f in vfmts if str(f.get("vcodec") or "").startswith("avc1")]
    best_v = max(avc or vfmts, key=lambda f: f.get("height") or 0, default=None)
    afmts = [f for f in formats if f.get("vcodec") == "none" and f.get("acodec") not in (None, "none")]
    m4a = [f for f in afmts if f.get("ext") == "m4a"]
    best_a = max(m4a or afmts, key=lambda f: f.get("abr") or 0, default=None)

    video_size = None
    if best_v:
        vsize = _fsize(best_v, duration)
        if best_v.get("acodec") not in (None, "none"):
            video_size = vsize  # format progresif: video+audio sudah 1 file
        elif vsize is not None and best_a is not None:
            asize = _fsize(best_a, duration)
            video_size = vsize + asize if asize is not None else None

    # mp3 hasil ekstraksi 192 kbps → ukuran = bitrate × durasi
    audio_size = (
        int(_MP3_BITRATE * duration / 8)
        if duration
        else (_fsize(best_a, duration) if best_a else None)
    )

    height = (best_v or {}).get("height")
    return {
        "type": "video",
        "title": info.get("title"),
        "uploader": info.get("uploader") or info.get("channel") or info.get("artist") or info.get("creator"),
        "duration": duration,
        "thumbnail": info.get("thumbnail"),
        "views": info.get("view_count"),
        "upload_date": info.get("upload_date"),
        "quality": f"{height}p" if height else None,
        "video_size": video_size,
        "audio_size": audio_size,
    }


def _parse_messages(stdout: str) -> list:
    """Output -J = array JSON pretty (indent 2); fallback per-baris bila mode jsonl aktif di config user."""
    stdout = stdout.strip()
    if not stdout:
        return []
    try:
        data = json.loads(stdout)
        return data if isinstance(data, list) else [data]
    except json.JSONDecodeError:
        msgs = []
        for line in stdout.splitlines():
            try:
                msgs.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return msgs


def _gallery_info(url: str) -> dict:
    exe = find_gallery_dl()
    if not exe:
        raise RuntimeError("gallery-dl tidak ditemukan di sistem")
    # -J (--resolve-json): ikut antrean antar-extractor → semua gambar terenumerasi
    #shortcut: galeri ratusan gambar bisa lewat timeout 30 detik — upgrade: batasi jumlah atau naikkan timeout
    try:
        out = subprocess.run(
            [exe, "-J", *gallery_credentials(url), url],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("gallery-dl timeout saat membaca info") from exc
    if out.returncode != 0:
        err = (out.stderr or "").strip()
        raise RuntimeError(f"gallery-dl gagal: {err.splitlines()[-1] if err else 'galat tak dikenal'}")

    # Pesan DataJob: (2, kwdict)=metadata galeri · (3, url, kwdict)=per gambar · (-1, {error})
    msgs = _parse_messages(out.stdout)
    for m in msgs:
        if m and m[0] == -1 and len(m) > 1 and isinstance(m[1], dict):
            raise RuntimeError(m[1].get("message") or m[1].get("error") or "gagal membaca galeri")
    dirs = [m[1] for m in msgs if len(m) > 1 and m[0] == 2 and isinstance(m[1], dict)]
    images = [m for m in msgs if len(m) > 2 and m[0] == 3]
    if not images:
        raise RuntimeError("galeri tidak ditemukan atau kosong")

    meta = dirs[0] if dirs else {}
    first = images[0][2]  # metadata gambar pertama
    sizes = [m[2].get("filesize") or m[2].get("size") for m in images if isinstance(m[2], dict)]
    raw_date = str(meta.get("date") or meta.get("created_at") or "")
    upload_date = raw_date[:10].replace("-", "") if len(raw_date) >= 10 and raw_date[4] == "-" else None
    return {
        "type": "gallery",
        "title": meta.get("title") or meta.get("gallery_title") or first.get("title") or meta.get("name"),
        "uploader": meta.get("uploader") or meta.get("user") or meta.get("username")
        or meta.get("author") or meta.get("owner") or meta.get("account_url") or first.get("uploader"),
        "duration": None,
        "thumbnail": images[0][1],  # URL gambar langsung → preview di kartu detail
        "views": None,
        "upload_date": upload_date,
        "quality": None,
        "video_size": None,
        "audio_size": None,
        "count": len(images),
        "images_size": sum(sizes) if sizes and all(sizes) else None,
    }


def fetch_info(url: str, type_: str) -> dict:
    """Metadata untuk preview. `type_` = "video" | "gallery" (hasil detector)."""
    try:
        return _video_info(url) if type_ == "video" else _gallery_info(url)
    except RuntimeError:
        raise
    except Exception as exc:  # galat engine → pesan ramah, jangan bocorkan detail internal
        raise RuntimeError(f"gagal membaca info: {exc.__class__.__name__}") from exc
