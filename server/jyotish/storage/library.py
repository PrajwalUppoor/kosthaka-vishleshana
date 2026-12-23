"""Chooses where people are kept: PostgreSQL when JYOTISH_DATABASE_URL is set, otherwise a file on this computer."""
import os

from .people import PeopleRepository, SqlitePeople, default_path


def open_library() -> PeopleRepository:
    url = os.environ.get("JYOTISH_DATABASE_URL", "").strip()
    if not url:
        return SqlitePeople(default_path())
    from .postgres import PostgresPeople  # a home computer does not need the driver
    try:
        return PostgresPeople(url)
    except Exception:  # the message must not repeat the address, which holds the password
        raise SystemExit("JYOTISH_DATABASE_URL is not a valid PostgreSQL address. Copy it again from Supabase: "
                         "Connect, then Session pooler, and put your database password in it. If the password has "
                         "symbols such as @ or #, reset it to letters and numbers.") from None


def check_library_is_kept() -> None:
    """A hosted app must not save people to a disk that is wiped on every restart."""
    if not os.environ.get("JYOTISH_DATABASE_URL", "").strip() and not os.environ.get("JYOTISH_DATA_DIR"):
        raise SystemExit("Set JYOTISH_DATABASE_URL to your Supabase session pooler address. Without it, saved people "
                         "would be lost at every restart. On a server with a permanent disk, set JYOTISH_DATA_DIR instead.")
