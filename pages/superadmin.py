"""Super Admin controls: admin creation, role management and database backup."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from modules.backup import create_backup, restore_backup
from config.settings import BACKUP_DIR
from modules.permissions import change_role, create_admin, delete_user, list_users, require_role


def render(user: dict) -> None:
    require_role(user, {"super_admin"})
    st.title("Super Admin")
    tab_create, tab_roles, tab_backup = st.tabs(["Buat Admin", "Kelola Pengguna", "Backup"])
    with tab_create:
        with st.form("create_admin"):
            username = st.text_input("Username admin")
            email = st.text_input("Email admin")
            password = st.text_input("Password sementara", type="password", help="Minimal 10 karakter, berisi huruf dan angka.")
            submitted = st.form_submit_button("Buat akun Admin")
        if submitted:
            try:
                create_admin(user, username, email, password)
                st.success("Akun Admin berhasil dibuat. Sampaikan kredensial awal secara aman.")
            except (ValueError, PermissionError) as exc:
                st.error(str(exc))
    with tab_roles:
        users = list_users()
        st.dataframe(pd.DataFrame([dict(r) for r in users]), width="stretch", hide_index=True)
        eligible = [r for r in users if r["role"] != "super_admin" and r["id"] != user["id"]]
        if eligible:
            target_id = st.selectbox("Akun", [r["id"] for r in eligible], format_func=lambda v: f"{next(r['username'] for r in eligible if r['id']==v)} · {next(r['role'] for r in eligible if r['id']==v)}")
            target = next(r for r in eligible if r["id"] == target_id)
            if target["role"] != "admin":
                new_role = st.selectbox("Role baru", ["user", "admin"])
                if st.button("Ubah role"):
                    try:
                        change_role(user, target_id, new_role)
                        st.success("Role diperbarui dan dicatat ke audit log.")
                        st.rerun()
                    except (ValueError, PermissionError) as exc:
                        st.error(str(exc))
            if st.checkbox("Konfirmasi penghapusan akun dan seluruh riwayat terkait", key="confirm_delete"):
                if st.button("Hapus akun terpilih", type="primary"):
                    try:
                        delete_user(user, target_id)
                        st.success("Akun beserta konten dan riwayatnya telah dihapus.")
                        st.rerun()
                    except (ValueError, PermissionError) as exc:
                        st.error(str(exc))
    with tab_backup:
        st.write("Buat salinan konsisten database SQLite ke folder backups.")
        if st.button("Buat backup sekarang"):
            try:
                path = create_backup(user)
                st.success(f"Backup dibuat: {path.name}")
                st.download_button("Download backup", data=path.read_bytes(), file_name=path.name, mime="application/vnd.sqlite3")
            except PermissionError as exc:
                st.error(str(exc))
        st.divider()
        st.subheader("Pulihkan database")
        backups = sorted(path.name for path in BACKUP_DIR.glob("*.sqlite3"))
        if backups:
            selected_backup = st.selectbox("Backup tervalidasi", backups)
            confirm = st.checkbox("Saya paham database aktif akan diganti. Salinan pengaman dibuat terlebih dahulu.")
            if st.button("Pulihkan backup", disabled=not confirm):
                try:
                    restored = restore_backup(user, selected_backup)
                    st.success(f"Database dipulihkan dari {selected_backup}. Muat ulang sesi jika diperlukan.")
                except (ValueError, PermissionError, OSError) as exc:
                    st.error(str(exc))
        else:
            st.info("Belum ada file backup untuk dipulihkan.")
