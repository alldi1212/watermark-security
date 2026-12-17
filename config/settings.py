"""Central settings for the local Watermark Security application."""
from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.environ.get("WATERMARK_DB_PATH", ROOT_DIR / "database" / "watermark.db"))
UPLOAD_DIR = Path(os.environ.get("WATERMARK_UPLOAD_DIR", ROOT_DIR / "uploads"))
OUTPUT_DIR = Path(os.environ.get("WATERMARK_OUTPUT_DIR", ROOT_DIR / "outputs"))
BACKUP_DIR = Path(os.environ.get("WATERMARK_BACKUP_DIR", ROOT_DIR / "backups"))
MAX_UPLOAD_MB_DEFAULT = 10
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
LOGIN_WINDOW_MINUTES = 15
LOGIN_MAX_FAILURES = 5
PASSWORD_MIN_LENGTH = 10

for directory in (DB_PATH.parent, UPLOAD_DIR, OUTPUT_DIR, BACKUP_DIR):
    directory.mkdir(parents=True, exist_ok=True)
