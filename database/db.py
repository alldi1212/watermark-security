"""SQLite connection and initialization helpers."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from config.settings import DB_PATH, ROOT_DIR


@contextmanager
def connect(db_path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    path = Path(db_path or DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 15000")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | Path | None = None) -> None:
    schema_path = ROOT_DIR / "database" / "schema.sql"
    schema = schema_path.read_text(encoding="utf-8")
    with connect(db_path) as conn:
        conn.executescript(schema)
        conn.execute(
            "INSERT OR IGNORE INTO system_settings(setting_key, setting_value) VALUES (?, ?)",
            ("max_upload_mb", "10"),
        )
        conn.execute(
            "INSERT OR IGNORE INTO system_settings(setting_key, setting_value) VALUES (?, ?)",
            ("default_watermark_opacity", "35"),
        )


def fetch_one(query: str, params: tuple = (), db_path: str | Path | None = None):
    with connect(db_path) as conn:
        return conn.execute(query, params).fetchone()


def fetch_all(query: str, params: tuple = (), db_path: str | Path | None = None):
    with connect(db_path) as conn:
        return conn.execute(query, params).fetchall()
