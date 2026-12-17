"""Consistent SQLite database backups."""
from __future__ import annotations

from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3
import tempfile
import uuid

from config.settings import BACKUP_DIR, DB_PATH
from database.db import connect
from modules.audit import record
from modules.permissions import require_role


def create_backup(actor: dict) -> Path:
    require_role(actor, {"super_admin"})
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    destination = BACKUP_DIR / f"watermark-backup-{timestamp}-{uuid.uuid4().hex[:8]}.sqlite3"
    with connect() as source:
        target = __import__("sqlite3").connect(destination)
        try:
            source.backup(target)
        finally:
            target.close()
    record(actor["id"], "database_backup", f"Backup database dibuat: {destination.name}.")
    return destination


def restore_backup(actor: dict, backup_name: str) -> Path:
    """Restore a validated local backup after taking a safety copy of the active database."""
    require_role(actor, {"super_admin"})
    if Path(backup_name).name != backup_name or not backup_name.endswith(".sqlite3"):
        raise ValueError("Nama file backup tidak valid.")
    source = (BACKUP_DIR / backup_name).resolve()
    if source.parent != BACKUP_DIR.resolve() or not source.is_file():
        raise ValueError("File backup tidak ditemukan.")
    candidate = sqlite3.connect(source)
    try:
        check = candidate.execute("PRAGMA integrity_check").fetchone()
        tables = {row[0] for row in candidate.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not check or check[0] != "ok" or not {"users", "watermark_history", "audit_logs"}.issubset(tables):
            raise ValueError("Backup gagal validasi integritas atau skema.")
    finally:
        candidate.close()

    create_backup(actor)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix="watermark-restore-", suffix=".sqlite3", dir=DB_PATH.parent)
    os.close(fd)
    temp_path = Path(temp_name)
    try:
        src = sqlite3.connect(source)
        dst = sqlite3.connect(temp_path)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        os.replace(temp_path, DB_PATH)
    finally:
        temp_path.unlink(missing_ok=True)
    record(actor["id"], "database_restore", f"Database dipulihkan dari {backup_name}.")
    return DB_PATH
