"""Who may reach the app. On this computer: local names only. Online: one host name and a password."""
import base64
import binascii
import os
import secrets
from dataclasses import dataclass

from fastapi import Request
from fastapi.responses import PlainTextResponse

LOCAL_HOSTS = ("127.0.0.1", "localhost")
SHORTEST_PASSWORD = 16


@dataclass(frozen=True)
class Access:
    hosts: tuple[str, ...] = LOCAL_HOSTS
    password: str | None = None

    @property
    def online(self) -> bool:
        return self.password is not None


def access_from_environment() -> Access:
    """Online when a host name is set. Render sets RENDER_EXTERNAL_HOSTNAME itself."""
    host = os.environ.get("JYOTISH_HOST") or os.environ.get("RENDER_EXTERNAL_HOSTNAME")
    if not host:
        return Access()
    password = os.environ.get("JYOTISH_PASSWORD", "")
    if len(password) < SHORTEST_PASSWORD:
        raise SystemExit(f"Set JYOTISH_PASSWORD to at least {SHORTEST_PASSWORD} characters before putting the app online.")
    return Access((host, *LOCAL_HOSTS), password)


def _given_password(request: Request) -> bytes:
    scheme, _, value = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "basic":
        return b""
    try:
        return base64.b64decode(value, validate=True).partition(b":")[2]
    except (binascii.Error, ValueError):
        return b""


def refusal(request: Request, access: Access) -> PlainTextResponse | None:
    """A reply that stops the request, or None to let it through. Any user name is accepted with the password."""
    if not access.online:
        return None
    if not secrets.compare_digest(_given_password(request), access.password.encode()):
        return PlainTextResponse("Password needed", 401, {"WWW-Authenticate": 'Basic realm="Jyotish", charset="UTF-8"'})
    if request.method not in ("GET", "HEAD") and request.headers.get("sec-fetch-site", "same-origin") != "same-origin":
        return PlainTextResponse("Changes must come from the app itself", 403)
    return None
