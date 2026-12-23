"""Runs the app: python -m jyotish [port]. It answers only on this computer unless a host name and password are set."""
import os
import sys
from threading import Thread

import uvicorn

from .api.access import access_from_environment
from .api.app import create_app
from .storage.library import check_library_is_kept
from .storage.places import places


def main() -> None:
    access = access_from_environment()
    if access.online:
        check_library_is_kept()
    Thread(target=places, daemon=True).start()  # so the first town search does not wait for the list
    port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", 8300))
    uvicorn.run(create_app(access=access), host="0.0.0.0" if access.online else "127.0.0.1", port=port)


if __name__ == "__main__":
    main()
