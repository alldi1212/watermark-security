"""User support report form and Admin report queue."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from modules.permissions import require_role
from modules.reports import list_reports, submit_report, update_report


def render(user: dict) -> None:
    require_role(user, {"user", "admin", "super_admin"})
    st.title("Laporan Pengguna")
    with st.form("new_user_report"):
        subject = st.text_input("Judul laporan", max_chars=120)
        description = st.text_area("Detail", max_chars=2000)
        submit = st.form_submit_button("Kirim laporan")
    if submit:
        try:
            submit_report(user, subject, description)
            st.success("Laporan berhasil dikirim.")
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))
    st.subheader("Laporan saya" if user["role"] == "user" else "Antrean laporan")
    rows = list_reports(user)
    if rows:
        st.dataframe(pd.DataFrame([dict(row) for row in rows]), width="stretch", hide_index=True)
    else:
        st.info("Belum ada laporan.")
    if user["role"] in {"admin", "super_admin"} and rows:
        report_id = st.selectbox("ID laporan", [r["id"] for r in rows])
        status = st.selectbox("Status baru", ["under_review", "resolved", "rejected"])
        if st.button("Perbarui status laporan"):
            try:
                update_report(user, report_id, status)
                st.success("Status laporan diperbarui dan dicatat.")
                st.rerun()
            except (ValueError, PermissionError) as exc:
                st.error(str(exc))
