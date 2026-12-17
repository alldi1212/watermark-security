"""Watermark history persistence and ownership-enforced lookup."""
from __future__ import annotations

import uuid
from pathlib import Path

from config.settings import OUTPUT_DIR
from database.db import connect, fetch_all, fetch_one
from modules.audit import record
from modules.permissions import require_role
from modules.security import safe_display_filename, sha256_bytes


def save_result(user: dict, original_name: str, watermark_type: str, watermark_text: str, data: bytes) -> str:
    require_role(user, {"user", "admin", "super_admin"})
    output_name = f"{uuid.uuid4().hex}.jpg"
    destination = OUTPUT_DIR / output_name
    destination.write_bytes(data)
    try:
        with connect() as conn:
            conn.execute(
                "INSERT INTO watermark_history(user_id,original_filename,output_filename,watermark_type,watermark_text,file_hash) VALUES(?,?,?,?,?,?)",
                (user["id"], safe_display_filename(original_name), output_name, watermark_type, watermark_text.strip()[:300] or None, sha256_bytes(data)),
            )
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    record(user["id"], "watermark_created", f"Watermark {watermark_type} dibuat; SHA-256 {sha256_bytes(data)}.")
    return output_name


def own_history(user: dict, limit: int = 250):
    require_role(user, {"user", "admin", "super_admin"})
    return fetch_all(
        "SELECT id, original_filename, output_filename, watermark_type, watermark_text, created_at, file_hash "
        "FROM watermark_history WHERE user_id=? ORDER BY id DESC LIMIT ?",
        (user["id"], max(1, min(limit, 1000))),
    )


def owned_file(user: dict, history_id: int) -> Path:
    require_role(user, {"user", "admin", "super_admin"})
    row = fetch_one("SELECT output_filename FROM watermark_history WHERE id=? AND user_id=?", (history_id, user["id"]))
    if not row:
        raise PermissionError("Riwayat tidak ditemukan atau bukan milik akun Anda.")
    name = row["output_filename"]
    if Path(name).name != name:
        raise ValueError("Nama file pada database tidak valid.")
    path = OUTPUT_DIR / name
    if not path.is_file():
        raise FileNotFoundError("File hasil tidak ditemukan.")
    return path


def all_history(limit: int = 500):
    return fetch_all(
        "SELECT h.id, u.username, h.original_filename, h.output_filename, h.watermark_type, h.created_at, h.file_hash "
        "FROM watermark_history h JOIN users u ON u.id=h.user_id ORDER BY h.id DESC LIMIT ?",
        (max(1, min(limit, 2000)),),
    )


def delete_history(actor: dict, history_id: int) -> None:
    require_role(actor, {"admin", "super_admin"})
    row = fetch_one("SELECT output_filename FROM watermark_history WHERE id=?", (history_id,))
    if not row:
        raise ValueError("Riwayat tidak ditemukan.")
    with connect() as conn:
        conn.execute("DELETE FROM watermark_history WHERE id=?", (history_id,))
    file_name = row["output_filename"]
    if Path(file_name).name == file_name:
        (OUTPUT_DIR / file_name).unlink(missing_ok=True)
    record(actor["id"], "history_deleted", f"Riwayat watermark #{history_id} dihapus.")
