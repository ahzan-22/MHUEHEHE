"""Klasifikasi URL: galeri gambar (gallery-dl) vs video/audio (yt-dlp)."""
from urllib.parse import urlparse

# Domain yang ditangani gallery-dl; selebihnya default ke yt-dlp
_GALLERY_DOMAINS = (
    "reddit.com",
    "redd.it",
    "redditgallery.com",
    "imgur.com",
    "pixiv.net",
    "deviantart.com",
    "artstation.com",
    "flickr.com",
    "pinterest.com",
    "pin.it",
    "tumblr.com",
)

# Host di dalam domain galeri yang tetap video (bukan gambar)
_VIDEO_HOSTS = ("v.redd.it",)


def detect(url: str) -> str:
    """Return "gallery" atau "video". Default: video (yt-dlp) jika tidak yakin."""
    host = (urlparse(url).hostname or "").lower()
    if host in _VIDEO_HOSTS:
        return "video"
    if any(host == d or host.endswith("." + d) for d in _GALLERY_DOMAINS):
        return "gallery"
    return "video"
