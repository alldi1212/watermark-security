"""Watermark generator UI."""
from __future__ import annotations

import io
import streamlit as st
from PIL import Image

from modules.auth import current_user
from modules.history import save_result
from modules.permissions import get_setting, require_role
from modules.security import validate_image_bytes
from modules.watermark import POSITIONS, apply_watermark, encode_jpeg


def render(user: dict) -> None:
    require_role(user, {"user", "admin", "super_admin"})
    st.title("Generator Watermark")
    max_mb = int(get_setting("max_upload_mb", "10"))
    uploaded = st.file_uploader("Pilih gambar asli", type=["jpg", "jpeg", "png"])
    logo = st.file_uploader("Logo opsional (PNG transparan)", type=["png"], key="logo_upload")
    c1, c2 = st.columns(2)
    text = c1.text_input("Teks watermark", max_chars=200)
    position = c2.selectbox("Posisi teks", list(POSITIONS))
    logo_position = st.selectbox("Posisi logo", list(POSITIONS), index=list(POSITIONS).index("Top Right")) if logo else "Top Right"
    c3, c4, c5 = st.columns(3)
    font_size = c3.slider("Ukuran teks", 12, 120, 36)
    opacity_default = int(get_setting("default_watermark_opacity", "35"))
    opacity = c4.slider("Opacity (%)", 5, 90, max(5, min(opacity_default, 90)))
    rotation = c5.slider("Rotasi (°)", -180, 180, 0)
    c6, c7 = st.columns(2)
    font_name = c6.selectbox("Font", ["Default", "Serif", "Mono"])
    color = c7.color_picker("Warna teks", "#FFFFFF")
    c8, c9 = st.columns(2)
    tiled = c8.checkbox("Watermark teks berulang")
    logo_scale = c9.slider("Ukuran logo relatif", 5, 60, 20) / 100

    if not uploaded:
        st.info(f"Format yang didukung: JPG, JPEG, PNG. Batas saat ini {max_mb} MB.")
        return
    try:
        original = validate_image_bytes(uploaded.getvalue(), uploaded.name, max_mb * 1024 * 1024)
        logo_bytes = logo.getvalue() if logo else None
        if logo_bytes:
            if len(logo_bytes) > max_mb * 1024 * 1024:
                raise ValueError(f"Ukuran logo melebihi batas {max_mb} MB.")
            with Image.open(io.BytesIO(logo_bytes)) as logo_probe:
                if logo_probe.format != "PNG":
                    raise ValueError("Logo harus berupa gambar PNG.")
                logo_probe.verify()
        if not text.strip() and not logo_bytes:
            st.warning("Masukkan teks atau unggah logo untuk melihat hasil.")
            st.image(original, caption="Gambar asli", width="stretch")
            return
        result, watermark_type = apply_watermark(
            original, text=text, logo_bytes=logo_bytes, font_size=font_size, font_name=font_name,
            color=color, opacity=opacity, rotation=rotation, position=position, tiled=tiled, logo_scale=logo_scale,
            logo_position=logo_position,
        )
        left, right = st.columns(2)
        left.image(original, caption="Sebelum", width="stretch")
        right.image(result, caption="Preview watermark", width="stretch")
        result_bytes = encode_jpeg(result)
        if st.button("Simpan hasil ke riwayat", type="primary"):
            fresh_user = current_user(st.session_state)
            if not fresh_user:
                st.error("Sesi berakhir. Silakan login kembali.")
                st.stop()
            save_result(fresh_user, uploaded.name, watermark_type, text, result_bytes)
            st.success("Watermark disimpan ke riwayat akun Anda.")
        st.download_button("Download preview", data=result_bytes, file_name="watermarked-image.jpg", mime="image/jpeg")
    except (ValueError, OSError) as exc:
        st.error(str(exc))
