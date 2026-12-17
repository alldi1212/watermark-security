"""Admin user management and activity reports."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from modules.permissions import list_users, require_role, set_user_status


def render(user: dict) -> None:
    require_role(user, {"admin", "super_admin"})
    st.title("Pengguna dan Laporan")
    search = st.text_input("Cari username/email")
    role = st.selectbox("Filter role", ["Semua", "user", "admin", "super_admin"])
    status = st.selectbox("Filter status", ["Semua", "active", "inactive"])
    users = list_users(search, role, status)
    st.dataframe(pd.DataFrame([dict(row) for row in users]), width="stretch", hide_index=True)
    st.subheader("Status akun")
    eligible = [row for row in users if row["role"] == "user" or user["role"] == "super_admin" and row["role"] == "admin"]
    if eligible:
        target_id = st.selectbox("Pilih akun", [row["id"] for row in eligible], format_func=lambda v: f"{next(r['username'] for r in eligible if r['id']==v)} (ID {v})")
        action = st.selectbox("Tindakan", ["Nonaktifkan", "Aktifkan"])
        if st.button("Simpan status"):
            try:
                set_user_status(user, target_id, "inactive" if action == "Nonaktifkan" else "active")
                st.success("Status akun diperbarui dan dicatat.")
                st.rerun()
            except (PermissionError, ValueError) as exc:
                st.error(str(exc))
    else:
        st.info("Tidak ada akun yang dapat dikelola dengan filter saat ini.")
