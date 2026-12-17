"""Shared dashboard and profile renderers."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from database.db import fetch_all, fetch_one
from modules.permissions import require_role


def metric_counts():
    return {
        "users": fetch_one("SELECT COUNT(*) n FROM users")["n"],
        "active": fetch_one("SELECT COUNT(*) n FROM users WHERE status='active'")["n"],
        "inactive": fetch_one("SELECT COUNT(*) n FROM users WHERE status='inactive'")["n"],
        "images": fetch_one("SELECT COUNT(*) n FROM watermark_history")["n"],
    }


def render_user_dashboard(user: dict) -> None:
    require_role(user, {"user"})
    st.title("Dashboard Saya")
    count = fetch_one("SELECT COUNT(*) n FROM watermark_history WHERE user_id=?", (user["id"],))["n"]
    a, b = st.columns(2)
    a.metric("Gambar diproses", count)
    b.metric("Watermark dibuat", count)
    st.subheader("Aktivitas terakhir")
    data = fetch_all(
        "SELECT original_filename AS 'File asli', watermark_type AS 'Jenis', created_at AS 'Waktu' "
        "FROM watermark_history WHERE user_id=? ORDER BY id DESC LIMIT 8", (user["id"],)
    )
    if data:
        st.dataframe(pd.DataFrame([dict(row) for row in data]), width="stretch", hide_index=True)
        from modules.history import own_history, owned_file
        latest = own_history(user, limit=1)
        if latest:
            try:
                st.subheader("Preview hasil terakhir")
                st.image(owned_file(user, latest[0]["id"]), width="stretch")
            except (PermissionError, FileNotFoundError):
                st.caption("File preview terakhir tidak tersedia.")
    else:
        st.info("Belum ada watermark. Buka Generator Watermark untuk memulai.")
    st.caption(f"Akun: {user['username']} · {user['email']}")


def render_admin_dashboard(user: dict) -> None:
    require_role(user, {"admin", "super_admin"})
    st.title("Dashboard Super Admin" if user["role"] == "super_admin" else "Dashboard Admin")
    stats = metric_counts()
    cols = st.columns(4)
    for col, label, key in zip(cols, ["Total pengguna", "Pengguna aktif", "Pengguna nonaktif", "Gambar diproses"], ["users", "active", "inactive", "images"]):
        col.metric(label, stats[key])
    st.subheader("Aktivitas watermark per hari")
    activity = fetch_all("SELECT substr(created_at,1,10) day, COUNT(*) total FROM watermark_history GROUP BY day ORDER BY day")
    if activity:
        import plotly.express as px
        chart_data = pd.DataFrame([dict(row) for row in activity])
        st.plotly_chart(px.bar(chart_data, x="day", y="total", labels={"day": "Tanggal", "total": "Jumlah"}, title="Watermark diproses per hari"), width="stretch")
    st.subheader("Aktivitas sistem terbaru")
    from modules.audit import recent
    logs = recent(30)
    if logs:
        st.dataframe(pd.DataFrame([dict(row) for row in logs]), width="stretch", hide_index=True)
    else:
        st.info("Belum ada aktivitas.")


def render_profile(user: dict) -> None:
    from modules.auth import change_password
    require_role(user, {"user", "admin", "super_admin"})
    st.title("Profil dan Password")
    st.write({"Username": user["username"], "Email": user["email"], "Role": user["role"], "Status": user["status"], "Dibuat": user["created_at"]})
    with st.form("change_password"):
        current = st.text_input("Password saat ini", type="password")
        new = st.text_input("Password baru", type="password", help="Minimal 10 karakter dan harus memuat huruf serta angka.")
        confirm = st.text_input("Ulangi password baru", type="password")
        submitted = st.form_submit_button("Ubah password")
    if submitted:
        try:
            if new != confirm:
                raise ValueError("Password baru tidak sama.")
            change_password(user["id"], current, new)
            st.success("Password berhasil diperbarui.")
        except ValueError as exc:
            st.error(str(exc))
