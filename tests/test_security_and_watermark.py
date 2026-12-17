from __future__ import annotations

import io
import unittest

from PIL import Image

from modules.security import hash_password, sha256_bytes, validate_image_bytes, verify_password
from modules.watermark import apply_watermark, encode_jpeg


def image_bytes(kind="PNG"):
    img = Image.new("RGB", (320, 220), (80, 120, 160))
    out = io.BytesIO()
    img.save(out, format=kind)
    return out.getvalue()


class SecurityAndWatermarkTests(unittest.TestCase):
    def test_password_hash_verifies_without_plaintext_storage(self):
        password = "SafePassword123"
        hashed = hash_password(password)
        self.assertNotEqual(password, hashed)
        self.assertTrue(verify_password(hashed, password))
        self.assertFalse(verify_password(hashed, "WrongPassword123"))

    def test_password_policy(self):
        with self.assertRaises(ValueError):
            hash_password("short")
        with self.assertRaises(ValueError):
            hash_password("lettersOnlyHere")

    def test_validates_image_signature_and_size(self):
        result = validate_image_bytes(image_bytes(), "sample.png", 100_000)
        self.assertEqual(result.size, (320, 220))
        with self.assertRaises(ValueError):
            validate_image_bytes(b"not an image", "fake.png", 100_000)
        with self.assertRaises(ValueError):
            validate_image_bytes(image_bytes(), "sample.gif", 100_000)
        with self.assertRaises(ValueError):
            validate_image_bytes(image_bytes(), "sample.png", 10)

    def test_text_and_logo_watermark_output_and_hash(self):
        base = Image.new("RGB", (320, 220), "navy")
        logo = Image.new("RGBA", (64, 64), (255, 0, 0, 150))
        logo_io = io.BytesIO()
        logo.save(logo_io, format="PNG")
        text_result, kind = apply_watermark(base, text="Copyright 2026", font_size=28, rotation=25, position="Center")
        self.assertEqual(kind, "text")
        logo_result, kind = apply_watermark(base, logo_bytes=logo_io.getvalue(), position="Bottom Right")
        self.assertEqual(kind, "logo")
        combined, kind = apply_watermark(base, text="Owner", logo_bytes=logo_io.getvalue(), tiled=True)
        self.assertEqual(kind, "text+logo")
        for result in (text_result, logo_result, combined):
            encoded = encode_jpeg(result)
            self.assertTrue(encoded.startswith(b"\xff\xd8"))
            self.assertEqual(len(sha256_bytes(encoded)), 64)

    def test_requires_at_least_one_watermark(self):
        with self.assertRaises(ValueError):
            apply_watermark(Image.new("RGB", (10, 10)))


if __name__ == "__main__":
    unittest.main()
