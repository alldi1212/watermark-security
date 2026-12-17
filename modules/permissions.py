"""Backend authorization guards and protected user-management actions."""
from __future__ import annotations

from database.db import connect, fetch_all, fetch_one
from modules.audit import record
from modules.security import hash_password, validate_identity

ROLES = {"user", "admin", "super_admin"}


def require_role(user: dict | None, allowed: set[str]) -> dict:
    if not user or user.get("status") != "active" or user.get("role") not in allowed:
        raise PermissionError("Anda tidak memiliki izin untuk tindakan ini.")
    return user


def list_users(search: str = "", role: str = "Semua", status: str = "Semua"):
    clauses, params = [], []
    if search.strip():
        term = f"%{search.strip()}%"
        clauses.append("(username LIKE ? OR email LIKE ?)")
        params.extend([term, term])
    if role in ROLES:
        clauses.append("role=?")
        params.append(role)
    if status in {"active", "inactive"}:
        clauses.append("status=?")
        params.append(status)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    return fetch_all("SELECT id, username, email, role, status, created_at, last_login FROM users" + where + " ORDER BY id DESC", tuple(params))


def set_user_status(actor: dict, target_id: int, status: str) -> None:
    require_role(actor, {"admin", "super_admin"})
    if status not in {"active", "inactive"}:
        raise ValueError("Status akun tidak valid.")
    target = fetch_one("SELECT id, username, role FROM users WHERE id=?", (target_id,))
    if not target:
        raise ValueError("Pengguna tidak ditemukan.")
    if actor["role"] == "admin" and target["role"] != "user":
        raise PermissionError("Admin hanya dapat mengubah status akun User.")
    if target["role"] == "super_admin":
        raise PermissionError("Akun Super Admin dilindungi.")
    if actor["id"] == target_id and status == "inactive":
        raise PermissionError("Anda tidak dapat menonaktifkan sesi sendiri melalui menu ini.")
    with connect() as conn:
        conn.execute("UPDATE users SET status=? WHERE id=?", (status, target_id))
    record(actor["id"], "user_status_changed", f"Status {target['username']} diubah menjadi {status}.")


def create_admin(actor: dict, username: str, email: str, password: str) -> int:
    require_role(actor, {"super_admin"})
    username, email = validate_identity(username, email)
    password_hash = hash_password(password)
    try:
        with connect() as conn:
            cur = conn.execute(
                "INSERT INTO users(username,email,password_hash,role) VALUES(?,?,?,'admin')",
                (username, email, password_hash),
            )
            new_id = int(cur.lastrowid)
    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise ValueError("Username atau email sudah digunakan.") from exc
        raise
    record(actor["id"], "admin_created", f"Akun admin {username} dibuat.")
    return new_id


def change_role(actor: dict, target_id: int, role: str) -> None:
    require_role(actor, {"super_admin"})
    if role not in ROLES:
        raise ValueError("Role tidak valid.")
    target = fetch_one("SELECT username, role FROM users WHERE id=?", (target_id,))
    if not target:
        raise ValueError("Pengguna tidak ditemukan.")
    if target["role"] == "super_admin" or actor["id"] == target_id:
        raise PermissionError("Role Super Admin dan role akun sendiri tidak dapat diubah dari menu ini.")
    if target["role"] == "admin" and role == "super_admin":
        raise PermissionError("Gunakan proses inisialisasi aman untuk akun Super Admin.")
    with connect() as conn:
        conn.execute("UPDATE users SET role=? WHERE id=?", (role, target_id))
    record(actor["id"], "role_changed", f"Role {target['username']} diubah dari {target['role']} menjadi {role}.")


def delete_user(actor: dict, target_id: int) -> None:
    require_role(actor, {"super_admin"})
    if actor["id"] == target_id:
        raise PermissionError("Super Admin tidak dapat menghapus akunnya sendiri.")
    target = fetch_one("SELECT username, role FROM users WHERE id=?", (target_id,))
    if not target:
        raise ValueError("Pengguna tidak ditemukan.")
    if target["role"] == "super_admin":
        raise PermissionError("Akun Super Admin dilindungi.")
    with connect() as conn:
        conn.execute("DELETE FROM users WHERE id=?", (target_id,))
    record(actor["id"], "user_deleted", f"Akun {target['username']} dan riwayatnya dihapus.")


def get_setting(key: str, default: str = "") -> str:
    row = fetch_one("SELECT setting_value FROM system_settings WHERE setting_key=?", (key,))
    return row["setting_value"] if row else default


def set_setting(actor: dict, key: str, value: str) -> None:
    require_role(actor, {"super_admin"})
    if key == "max_upload_mb":
        if not value.isdigit() or not 1 <= int(value) <= 50:
            raise ValueError("Batas upload harus antara 1 dan 50 MB.")
    elif key == "default_watermark_opacity":
        if not value.isdigit() or not 5 <= int(value) <= 90:
            raise ValueError("Opacity default harus antara 5 dan 90%.")
    else:
        raise ValueError("Pengaturan tidak dikenal.")
    with connect() as conn:
        conn.execute(
            "INSERT INTO system_settings(setting_key,setting_value,updated_at) VALUES(?,?,CURRENT_TIMESTAMP) "
            "ON CONFLICT(setting_key) DO UPDATE SET setting_value=excluded.setting_value,updated_at=CURRENT_TIMESTAMP",
            (key, value),
        )
    record(actor["id"], "setting_changed", f"Pengaturan {key} diperbarui.")
