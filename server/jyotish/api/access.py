"""Who may reach the app. On this computer: local names only and no accounts. Online: one host name, with accounts."""
import os
import time
from collections import deque
from dataclasses import dataclass
from threading import Lock
from urllib.parse import urlsplit

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

LOCAL_HOSTS = ("127.0.0.1", "localhost")


@dataclass(frozen=True)
class Access:
    hosts: tuple[str, ...] = LOCAL_HOSTS
    online: bool = False


def access_from_environment() -> Access:
    """Online when a host name is set. Render sets RENDER_EXTERNAL_HOSTNAME itself."""
    host = os.environ.get("JYOTISH_HOST") or os.environ.get("RENDER_EXTERNAL_HOSTNAME")
    return Access((host, *LOCAL_HOSTS), True) if host else Access()


def from_another_site(request: Request) -> JSONResponse | None:
    """Stops another web page from making changes through a signed-in browser."""
    if request.method in ("GET", "HEAD"):
        return None
    site, origin = request.headers.get("sec-fetch-site", "same-origin"), request.headers.get("origin")
    if site == "same-origin" and (not origin or urlsplit(origin).netloc == request.headers.get("host")):
        return None
    return JSONResponse({"detail": "Changes must come from the app itself"}, 403)


class Limiter:
    """Counts recent tries per key in memory. Enough for one small server; a restart clears it."""

    def __init__(self, clock=time.monotonic):
        self._clock, self._tries, self._lock = clock, {}, Lock()

    def check(self, key: str, most: int, seconds: int) -> None:
        with self._lock:
            tries, at = self._recent(key, seconds), self._clock()
            if len(tries) >= most:
                wait = max(1, round((seconds - (at - tries[0])) / 60))
                raise HTTPException(429, f"Too many tries. Wait {wait} minute{'' if wait == 1 else 's'}, then try again.")

    def add(self, key: str, seconds: int) -> None:
        with self._lock:
            if len(self._tries) > 10_000:
                self._tries = dict(list(self._tries.items())[5_000:])
            self._tries.setdefault(key, deque()).append(self._clock())

    def _recent(self, key: str, seconds: int) -> deque:
        tries = self._tries.get(key, deque())
        while tries and self._clock() - tries[0] >= seconds:
            tries.popleft()
        if not tries:
            self._tries.pop(key, None)
        return tries


def visitor(request: Request) -> str:
    """The visitor's network address. Render is reached through Cloudflare, which always sets this header itself."""
    if request.app.state.access.online and (address := request.headers.get("cf-connecting-ip")):
        return address
    return request.client.host if request.client else "unknown"
