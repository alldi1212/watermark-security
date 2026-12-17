"""Account registration, login throttling and server-side session checks."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from config.settings import LOGIN_MAX_FAILURES, LOGIN_WINDOW_MINUTES
from database.db import connect, fetch_one
from modules.audit import record
from modules.security import hash_password, validate_identity, verify_password


def register_user(username: str, email: str, password: str) -> int:
    username, email = validate_identity(username, email)
    password_hash = hash_password(password)
    try:
        with connect() as conn:
            cur = conn.execute(
                "INSERT INTO users(username, email, password_hash, role) VALUES (?, ?, ?, 'user')",
                (username, email, password_hash),
            )
            user_id = int(cur.lastrowid)
    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise ValueError("Username atau email sudah digunakan.") from exc
        raise
    record(user_id, "register", "Akun user baru dibuat.")
    return user_id


def _record_attempt(username: str, success: bool) -> None:
    with connect() as conn:
        conn.execute("INSERT INTO login_attempts(username, success) VALUES (?, ?)", (username.strip(), int(success)))


def authenticate(username: str, password: str) -> dict | None:
    username = username.strip()
    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=LOGIN_WINDOW_MINUTES)).strftime("%Y-%m-%d %H:%M:%S")
    attempts = fetch_one(
        "SELECT COUNT(*) AS n FROM login_attempts WHERE username=? COLLATE NOCASE AND success=0 AND attempted_at >= ?",
        (username, cutoff),
    )
    if attempts and attempts["n"] >= LOGIN_MAX_FAILURES:
        _record_attempt(username, False)
        return None
    row = fetch_one("SELECT id, username, email, password_hash, role, status FROM users WHERE username=? COLLATE NOCASE", (username,))
    valid = bool(row and row["status"] == "active" and verify_password(row["password_hash"], password))
    _record_attempt(username, valid)
    if not valid:
        record(row["id"] if row else None, "login_failed", "Login gagal atau akun tidak aktif.")
        return None
    with connect() as conn:
        conn.execute("UPDATE users SET last_login=CURRENT_TIMESTAMP WHERE id=?", (row["id"],))
    record(row["id"], "login", "Login berhasil.")
    return {"id": row["id"], "username": row["username"], "email": row["email"]}


def current_user(session_state) -> dict | None:
    """Load role/status from SQLite each time; never trust a role cached in session state."""
    user_id = session_state.get("user_id")
    if not user_id:
        return None
    row = fetch_one("SELECT id, username, email, role, status, created_at, last_login FROM users WHERE id=?", (user_id,))
    if not row or row["status"] != "active":
        session_state.clear()
        return None
    return dict(row)


def change_password(user_id: int, current_password: str, new_password: str) -> None:
    row = fetch_one("SELECT password_hash FROM users WHERE id=?", (user_id,))
    if not row or not verify_password(row["password_hash"], current_password):
        raise ValueError("Password saat ini tidak cocok.")
    new_hash = hash_password(new_password)
    with connect() as conn:
        conn.execute("UPDATE users SET password_hash=? WHERE id=?", (new_hash, user_id))
    record(user_id, "password_changed", "Password akun diperbarui.")
