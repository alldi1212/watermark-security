"""Watermark Security System — Streamlit application."""
from __future__ import annotations

import os
import streamlit as st

from database.db import init_db
from modules.auth import authenticate, current_user, register_user
from modules.setup_admin import bootstrap_super_admin_from_mapping, create_first_super_admin, has_super_admin
from pages.admin import render as render_admin
from pages.common import render_admin_dashboard, render_profile, render_user_dashboard
from pages.generator import render as render_generator
from pages.history import render as render_history
from pages.reports import render as render_reports
from pages.settings import render as render_settings
from pages.superadmin import render as render_superadmin

st.set_page_config(page_title="Watermark Security System", page_icon="🔐", layout="wide")
init_db()


def _bootstrap_super_admin() -> str | None:
    try:
        if bootstrap_super_admin_from_mapping(os.environ):
            return None
        if hasattr(st, "secrets") and "SUPER_ADMIN_USERNAME" in st.secrets:
            bootstrap_super_admin_from_mapping(st.secrets)
    except ValueError as exc:
        return f"Konfigurasi bootstrap Super Admin tidak valid: {exc}"
    except Exception:
        # st.secrets raises when no secrets.toml is configured; ignore cleanly.
        return None
    return None


_bootstrap_error = _bootstrap_super_admin()
st.markdown("""
<style>
.stApp { background: #0b1220; color: #e7edf6; }
[data-testid="stSidebar"] { background: #101b2d; }
[data-testid="stMetric"] { background: #14253d; padding: 16px; border-radius: 12px; border: 1px solid #263b56; }
div.stButton > button[kind="primary"] { background: #2878c7; border: 0; }
h1,h2,h3 { color: #eaf2ff; }
</style>
""", unsafe_allow_html=True)


def login_view() -> None:
    st.title("Watermark Security System")
    st.caption("Lindungi identitas dan hak cipta gambar Anda.")
    if _bootstrap_error:
        st.warning(_bootstrap_error)
    needs_super_admin = not has_super_admin()
    tab_titles = ["Login", "Registrasi User"]
    if needs_super_admin:
        tab_titles.append("Setup Super Admin")
    tabs = st.tabs(tab_titles)
    login_tab, register_tab = tabs[0], tabs[1]
    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Masuk", type="primary")
        if submit:
            user = authenticate(username, password)
            if user:
                st.session_state["user_id"] = user["id"]
                st.rerun()
            st.error("Login gagal, akun tidak aktif, atau percobaan login dibatasi.")
    with register_tab:
        with st.form("register_form"):
            username = st.text_input("Username", key="register_username")
            email = st.text_input("Email")
            password = st.text_input("Password", type="password", key="register_password", help="Minimal 10 karakter, harus berisi huruf dan angka.")
            confirm = st.text_input("Ulangi password", type="password")
            submit = st.form_submit_button("Buat akun")
        if submit:
            try:
                if password != confirm:
                    raise ValueError("Password tidak sama.")
                register_user(username, email, password)
                st.success("Akun berhasil dibuat. Silakan login.")
            except ValueError as exc:
                st.error(str(exc))
    if needs_super_admin:
        with tabs[2]:
            st.info(
                "Belum ada Super Admin terdaftar. Anda dapat membuatnya sekali di sini, atau atur "
                "`SUPER_ADMIN_USERNAME`, `SUPER_ADMIN_EMAIL`, dan `SUPER_ADMIN_PASSWORD` di Streamlit Secrets."
            )
            with st.form("setup_super_admin_form"):
                sa_username = st.text_input("Username Super Admin", key="sa_username")
                sa_email = st.text_input("Email Super Admin", key="sa_email")
                sa_password = st.text_input(
                    "Password Super Admin",
                    type="password",
                    key="sa_password",
                    help="Minimal 10 karakter, harus berisi huruf dan angka.",
                )
                sa_confirm = st.text_input("Ulangi password", type="password", key="sa_confirm")
                sa_submit = st.form_submit_button("Buat Super Admin", type="primary")
            if sa_submit:
                try:
                    if sa_password != sa_confirm:
                        raise ValueError("Password tidak sama.")
                    create_first_super_admin(sa_username, sa_email, sa_password)
                    st.success("Super Admin pertama berhasil dibuat. Silakan login.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))


user = current_user(st.session_state)
if not user:
    st.navigation([st.Page(login_view, title="Login", default=True)], position="hidden").run()
else:
    with st.sidebar:
        st.title("Watermark Security")
        st.caption(f"{user['username']} · {user['role'].replace('_', ' ').title()}")
        if st.button("Logout"):
            st.session_state.clear()
            st.rerun()

    navigation_pages = [
        st.Page(lambda: render_user_dashboard(user) if user["role"] == "user" else render_admin_dashboard(user), title="Dashboard", url_path="dashboard", default=True),
        st.Page(lambda: render_generator(user), title="Generator Watermark", url_path="generator"),
        st.Page(lambda: render_history(user), title="Riwayat", url_path="riwayat"),
        st.Page(lambda: render_reports(user), title="Laporan", url_path="laporan"),
        st.Page(lambda: render_profile(user), title="Profil", url_path="profil"),
    ]
    if user["role"] in {"admin", "super_admin"}:
        navigation_pages.extend([
            st.Page(lambda: render_admin_dashboard(user), title="Dashboard Admin", url_path="admin-dashboard"),
            st.Page(lambda: render_admin(user), title="Pengguna dan Laporan", url_path="pengguna"),
            st.Page(lambda: render_settings(user), title="Pengaturan dan Audit", url_path="pengaturan"),
        ])
    if user["role"] == "super_admin":
        navigation_pages.append(st.Page(lambda: render_superadmin(user), title="Super Admin", url_path="super-admin"))
    st.navigation(navigation_pages).run()
