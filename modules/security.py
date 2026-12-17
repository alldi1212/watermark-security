"""Input validation, password hashing and file integrity helpers."""
from __future__ import annotations

import hashlib
import io
import re
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from PIL import Image, UnidentifiedImageError

from config.settings import ALLOWED_EXTENSIONS, ALLOWED_IMAGE_FORMATS, PASSWORD_MIN_LENGTH

_hasher = PasswordHasher()
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def hash_password(password: str) -> str:
    validate_password(password)
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError, TypeError):
        return False


def validate_password(password: str) -> None:
    if len(password) < PASSWORD_MIN_LENGTH:
        raise ValueError(f"Password minimal {PASSWORD_MIN_LENGTH} karakter.")
    if not any(ch.isalpha() for ch in password) or not any(ch.isdigit() for ch in password):
        raise ValueError("Password harus memuat huruf dan angka.")


def validate_identity(username: str, email: str) -> tuple[str, str]:
    username = username.strip()
    email = email.strip().lower()
    if not USERNAME_RE.fullmatch(username):
        raise ValueError("Username harus 3–32 karakter: huruf, angka, titik, garis bawah, atau tanda hubung.")
    if not EMAIL_RE.fullmatch(email) or len(email) > 254:
        raise ValueError("Format email tidak valid.")
    return username, email


def safe_display_filename(name: str) -> str:
    # Keep only a short display label. Never use this value to form a filesystem path.
    label = Path(name.replace("\\", "/")).name
    label = re.sub(r"[^A-Za-z0-9._ -]", "_", label).strip(" .")
    return (label or "image")[:120]


def validate_image_bytes(data: bytes, filename: str, max_bytes: int) -> Image.Image:
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ValueError("Format file harus JPG, JPEG, atau PNG.")
    if not data or len(data) > max_bytes:
        raise ValueError(f"Ukuran gambar harus lebih dari 0 dan maksimal {max_bytes // (1024 * 1024)} MB.")
    try:
        with Image.open(io.BytesIO(data)) as probe:
            if probe.format not in ALLOWED_IMAGE_FORMATS:
                raise ValueError("Konten file bukan gambar JPEG atau PNG yang didukung.")
            probe.verify()
        image = Image.open(io.BytesIO(data))
        image.load()
        if image.width * image.height > 50_000_000:
            raise ValueError("Resolusi gambar terlalu besar untuk diproses.")
        return image.copy()
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("File gambar rusak atau tidak valid.") from exc


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
