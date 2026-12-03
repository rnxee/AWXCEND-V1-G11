"""Errors go to a log file in the user data folder, never to the screen.

A packaged desktop app has no console, so print() output would be lost. The file rotates at 1 MB and
keeps three old copies. Only error details are logged: never passwords, tokens or personal data.
"""
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from data.paths import data_dir

LOG_NAME = "awxcend.log"
_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def setup_logging(folder: Path | None = None) -> Path:
    """Send INFO and above from every module to the log file. Returns the file's path.

    Safe to call more than once: a second call doesn't add a second handler.
    """
    path = (folder or data_dir()) / LOG_NAME
    root = logging.getLogger()
    if not any(isinstance(h, RotatingFileHandler) and Path(h.baseFilename) == path for h in root.handlers):
        handler = RotatingFileHandler(path, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
        handler.setFormatter(logging.Formatter(_FORMAT))
        root.addHandler(handler)
    root.setLevel(logging.INFO)
    return path
