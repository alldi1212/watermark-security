"""Reset an account password from the local console (no web endpoint).

Run from the project directory with: python -m modules.reset_password
Anyone able to run this command needs local access to the application's database.
"""
from __future__ import annotations

import getpass

from database.db import connect, fetch_one, init_db
from modules.security import hash_password


def reset_account_password(username: str, new_password: str) -> str:
    """Set a new password for an existing local account and return its role."""
    username = username.strip()
    if not username:
        raise ValueError("Username tidak boleh kosong.")
    new_hash = hash_password(new_password)
    with connect() as conn:
        account = conn.execute(
            "SELECT id, username, role FROM users WHERE username=? COLLATE NOCASE", (username,)
        ).fetchone()
        if not account:
            raise ValueError("Akun tidak ditemukan pada database proyek ini.")
        conn.execute("UPDATE users SET password_hash=? WHERE id=?", (new_hash, account["id"]))
        conn.execute(
            "INSERT INTO audit_logs(user_id,action,description) VALUES(NULL,?,?)",
            ("password_reset_cli", f"Password akun {account['username']} direset dari konsol lokal."),
        )
    return account["role"]


def main() -> None:
    init_db()
    username = input("Username akun yang akan direset: ").strip()
    account = fetch_one("SELECT username, role FROM users WHERE username=? COLLATE NOCASE", (username,))
    if not account:
        raise SystemExit("Akun tidak ditemukan. Pastikan Anda menjalankan perintah dari folder proyek yang benar.")
    print(f"Akun ditemukan: {account['username']} (role: {account['role']}).")
    if input("Ketik RESET untuk melanjutkan: ").strip() != "RESET":
        raise SystemExit("Reset dibatalkan.")
    password = getpass.getpass("Password baru (minimal 10 karakter, huruf dan angka): ")
    confirm = getpass.getpass("Ulangi password baru: ")
    if password != confirm:
        raise SystemExit("Password tidak sama. Reset dibatalkan.")
    try:
        role = reset_account_password(username, password)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    print(f"Password akun {username} ({role}) berhasil direset. Silakan login kembali.")


if __name__ == "__main__":
    main()
