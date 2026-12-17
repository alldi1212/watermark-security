"""Audit log operations."""
from __future__ import annotations

from database.db import connect, fetch_all


def record(user_id: int | None, action: str, description: str, ip_address: str | None = None) -> None:
    # IP collection is intentionally disabled unless a trusted proxy integration is configured.
    with connect() as conn:
        conn.execute(
            "INSERT INTO audit_logs(user_id, action, description, ip_address) VALUES (?, ?, ?, ?)",
            (user_id, action[:80], description[:500], ip_address),
        )


def recent(limit: int = 200):
    return fetch_all(
        "SELECT a.id, u.username, a.action, a.description, a.ip_address, a.created_at "
        "FROM audit_logs a LEFT JOIN users u ON u.id=a.user_id ORDER BY a.id DESC LIMIT ?",
        (max(1, min(int(limit), 1000)),),
    )
