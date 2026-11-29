import ipaddress
import re
from urllib.parse import urlsplit, urlunsplit

VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")

def safe_external_url(value: str) -> str | None:
    """Validate a link for display. The app never fetches arbitrary result URLs."""
    try:
        parts = urlsplit(value.strip())
        if parts.scheme not in {"http", "https"} or not parts.hostname or parts.username or parts.password:
            return None
        try:
            port = parts.port
        except ValueError:
            return None
        if port not in {None, 80, 443}:
            return None
        host = parts.hostname.rstrip(".").lower()
        if host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
            return None
        if re.fullmatch(r"[0-9.]+", host) or re.fullmatch(r"0x[0-9a-f]+", host):
            try:
                ip = ipaddress.ip_address(host)
                if not ip.is_global: return None
            except ValueError:
                return None
        try:
            ip = ipaddress.ip_address(host.strip("[]"))
            if not ip.is_global:
                return None
        except ValueError:
            pass
        return urlunsplit((parts.scheme, parts.netloc, parts.path, parts.query, ""))
    except (TypeError, ValueError):
        return None

def youtube_video_id(value: str) -> str | None:
    try:
        parts = urlsplit(value)
        host = (parts.hostname or "").lower()
        candidate = None
        if host in {"youtube.com", "www.youtube.com", "m.youtube.com", "youtube-nocookie.com", "www.youtube-nocookie.com"}:
            if parts.path == "/watch":
                from urllib.parse import parse_qs
                candidate = parse_qs(parts.query).get("v", [None])[0]
            elif parts.path.startswith(("/embed/", "/shorts/")):
                candidate = parts.path.split("/")[2]
        elif host == "youtu.be":
            candidate = parts.path.strip("/").split("/")[0]
        return candidate if candidate and VIDEO_ID.fullmatch(candidate) else None
    except (TypeError, ValueError, IndexError):
        return None
