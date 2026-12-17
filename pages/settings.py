"""Super Admin system configuration and audit log view."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from modules.audit import recent
from modules.permissions import get_setting, require_role, set_setting


def render(user: dict) -> None:
    require_role(user, {"admin", "super_admin"})
    st.title("Pengaturan dan Audit")
    if user["role"] == "super_admin":
        st.subheader("Konfigurasi sistem")
        max_mb = st.number_input("Batas ukuran upload (MB)", min_value=1, max_value=50, value=int(get_setting("max_upload_mb", "10")))
        opacity = st.number_input("Opacity watermark default (%)", min_value=5, max_value=90, value=int(get_setting("default_watermark_opacity", "35")))
        if st.button("Simpan konfigurasi"):
            try:
                set_setting(user, "max_upload_mb", str(max_mb))
                set_setting(user, "default_watermark_opacity", str(opacity))
                st.success("Konfigurasi disimpan dan dicatat.")
            except (ValueError, PermissionError) as exc:
                st.error(str(exc))
    st.subheader("Audit log")
    logs = recent(500 if user["role"] == "super_admin" else 100)
    if logs:
        st.dataframe(pd.DataFrame([dict(row) for row in logs]), width="stretch", hide_index=True)
    else:
        st.info("Belum ada catatan audit.")
