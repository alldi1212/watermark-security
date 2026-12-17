"""User report submission and role-protected report management."""
from __future__ import annotations

from database.db import connect, fetch_all, fetch_one
from modules.audit import record
from modules.permissions import require_role


def submit_report(user: dict, subject: str, description: str) -> int:
    require_role(user, {"user", "admin", "super_admin"})
    subject, description = subject.strip(), description.strip()
    if not 4 <= len(subject) <= 120 or not 10 <= len(description) <= 2000:
        raise ValueError("Judul harus 4–120 karakter dan laporan harus 10–2.000 karakter.")
    with connect() as conn:
        cursor = conn.execute("INSERT INTO user_reports(user_id,subject,description) VALUES(?,?,?)", (user["id"], subject, description))
        report_id = int(cursor.lastrowid)
    record(user["id"], "report_submitted", f"Laporan pengguna #{report_id} dikirim.")
    return report_id


def list_reports(user: dict):
    require_role(user, {"user", "admin", "super_admin"})
    if user["role"] == "user":
        return fetch_all(
            "SELECT r.id,u.username,r.subject,r.description,r.status,r.created_at,r.handled_at "
            "FROM user_reports r JOIN users u ON u.id=r.user_id WHERE r.user_id=? ORDER BY r.id DESC",
            (user["id"],),
        )
    return fetch_all(
        "SELECT r.id,u.username,r.subject,r.description,r.status,r.created_at,h.username handled_by,r.handled_at "
        "FROM user_reports r JOIN users u ON u.id=r.user_id LEFT JOIN users h ON h.id=r.handled_by ORDER BY r.id DESC"
    )


def update_report(user: dict, report_id: int, status: str) -> None:
    require_role(user, {"admin", "super_admin"})
    if status not in {"under_review", "resolved", "rejected"}:
        raise ValueError("Status laporan tidak valid.")
    target = fetch_one("SELECT id FROM user_reports WHERE id=?", (report_id,))
    if not target:
        raise ValueError("Laporan tidak ditemukan.")
    with connect() as conn:
        conn.execute("UPDATE user_reports SET status=?,handled_by=?,handled_at=CURRENT_TIMESTAMP WHERE id=?", (status, user["id"], report_id))
    record(user["id"], "report_status_changed", f"Status laporan #{report_id} menjadi {status}.")
