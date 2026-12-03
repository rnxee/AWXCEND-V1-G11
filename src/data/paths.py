"""Where the app keeps its own files (log file, API cache) on the user's device.

Never beside the code: a packaged app's folder may be read-only, and it is replaced on every update.
Flet sets FLET_APP_STORAGE_DATA for packaged apps; otherwise the OS's normal per-user data folder is used.
"""
import os
import sys
from pathlib import Path

APP_FOLDER = "AWXCEND"


def data_dir() -> Path:
    """The per-user data folder for AWXCEND, created if it doesn't exist yet."""
    flet_dir = os.environ.get("FLET_APP_STORAGE_DATA")
    if flet_dir:
        path = Path(flet_dir)
    elif sys.platform == "win32":
        path = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / APP_FOLDER
    elif sys.platform == "darwin":
        path = Path.home() / "Library" / "Application Support" / APP_FOLDER
    else:
        path = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / APP_FOLDER
    path.mkdir(parents=True, exist_ok=True)
    return path
