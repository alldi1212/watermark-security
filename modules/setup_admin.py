"""One-time interactive or secrets-based setup for the first Super Admin. Run: python -m modules.setup_admin"""
from __future__ import annotations

import getpass
from collections.abc import Mapping

from database.db import connect, fetch_one, init_db
from modules.security import hash_password, validate_identity


def has_super_admin() -> bool:
    init_db()
    return bool(fetch_one("SELECT 1 FROM users WHERE role='super_admin' LIMIT 1"))


def create_first_super_admin(username: str, email: str, password: str) -> int:
    init_db()
    username, email = validate_identity(username, email)
    password_hash = hash_password(password)
    with connect() as conn:
        if conn.execute("SELECT 1 FROM users WHERE role='super_admin' LIMIT 1").fetchone():
            raise ValueError("Super Admin sudah terdaftar. Setup pertama hanya dapat digunakan sekali.")
        cursor = conn.execute(
            "INSERT INTO users(username,email,password_hash,role) VALUES(?,?,?,'super_admin')",
            (username, email, password_hash),
        )
        return int(cursor.lastrowid)


def bootstrap_super_admin_from_mapping(config: Mapping[str, object]) -> bool:
    """Create the initial Super Admin once from env/secrets when none exists yet."""
    if has_super_admin():
        return False
    username = str(config.get("SUPER_ADMIN_USERNAME") or "").strip()
    email = str(config.get("SUPER_ADMIN_EMAIL") or "").strip()
    password = str(config.get("SUPER_ADMIN_PASSWORD") or "")
    if not (username and email and password):
        return False
    create_first_super_admin(username, email, password)
    return True


def main() -> None:
    print("Setup Super Admin pertama. Tidak ada password default.")
    username = input("Username: ").strip()
    email = input("Email: ").strip()
    password = getpass.getpass("Password baru (minimal 10 karakter, huruf dan angka): ")
    confirm = getpass.getpass("Ulangi password: ")
    if password != confirm:
        raise SystemExit("Password tidak sama. Setup dibatalkan.")
    user_id = create_first_super_admin(username, email, password)
    print(f"Super Admin berhasil dibuat (ID {user_id}). Simpan kredensial dengan aman.")


if __name__ == "__main__":
    main()
