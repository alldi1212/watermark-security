"""History pages with ownership filtering and admin moderation."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from modules.history import all_history, delete_history, own_history, owned_file
from modules.permissions import require_role


def render(user: dict) -> None:
    require_role(user, {"user", "admin", "super_admin"})
    st.title("Riwayat Watermark")
    rows = own_history(user)
    if not rows:
        st.info("Belum ada hasil watermark.")
        return
    st.dataframe(pd.DataFrame([{k: row[k] for k in ("id", "original_filename", "watermark_type", "watermark_text", "created_at", "file_hash")} for row in rows]), width="stretch", hide_index=True)
    ids = [row["id"] for row in rows]
    selected = st.selectbox("Pilih hasil untuk diunduh", ids, format_func=lambda value: f"#{value} · {next(r['original_filename'] for r in rows if r['id']==value)}")
    try:
        file_path = owned_file(user, selected)
        st.download_button("Download hasil", data=file_path.read_bytes(), file_name="watermarked-image.jpg", mime="image/jpeg")
    except (PermissionError, FileNotFoundError, ValueError) as exc:
        st.error(str(exc))
    if user["role"] in {"admin", "super_admin"}:
        st.divider()
        st.subheader("Moderasi konten")
        system_rows = all_history()
        st.dataframe(pd.DataFrame([{k: row[k] for k in ("id", "username", "original_filename", "watermark_type", "created_at")} for row in system_rows]), width="stretch", hide_index=True)
        target = st.number_input("ID riwayat untuk dihapus", min_value=1, step=1, key="moderation_id")
        if st.button("Hapus konten/riwayat", type="secondary"):
            try:
                delete_history(user, int(target))
                st.success("Riwayat dan file hasil telah dihapus.")
                st.rerun()
            except (PermissionError, ValueError) as exc:
                st.error(str(exc))
