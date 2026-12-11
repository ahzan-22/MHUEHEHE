"""Validasi URL (anti-SSRF) dan sanitasi nama file output."""
import ipaddress
import re
import socket
from urllib.parse import urlparse


class InvalidURLError(ValueError):
    """URL ditolak karena gagal validasi/keamanan."""


def _is_blocked_ip(host: str) -> bool:
    """True untuk IP privat, loopback, link-local, dan reserved (bukan publik)."""
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False  # bukan literal IP
    return not ip.is_global


def validate_url(url: str) -> str:
    """Hanya izinkan http/https ke host publik. Tolak localhost & IP privat (SSRF)."""
    url = (url or "").strip()
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise InvalidURLError("URL harus diawali http:// atau https://")
    host = (parsed.hostname or "").lower()
    if not host:
        raise InvalidURLError("URL tidak memiliki host yang valid")
    if host == "localhost" or host.endswith((".localhost", ".local")):
        raise InvalidURLError("URL lokal (localhost) ditolak")
    if _is_blocked_ip(host):
        raise InvalidURLError("URL menuju IP lokal/privat ditolak")
    # Cegah SSRF via DNS: pastikan hasil resolusi juga alamat publik
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError as exc:
        raise InvalidURLError(f"Domain tidak dapat diselesaikan: {host}") from exc
    for info in infos:
        if _is_blocked_ip(info[4][0]):
            raise InvalidURLError("URL menuju jaringan privat/lokal ditolak")
    return url


_ILLEGAL = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def sanitize_filename(name: str, fallback: str = "file") -> str:
    """Bersihkan nama file dari karakter terlarang dan path traversal."""
    name = _ILLEGAL.sub("_", name).strip(" .")
    name = re.sub(r"\s+", " ", name)
    return name[:150] or fallback
