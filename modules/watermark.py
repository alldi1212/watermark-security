"""Text and transparent-logo watermark composition with Pillow."""
from __future__ import annotations

import io
from PIL import Image, ImageDraw, ImageFont

POSITIONS = {
    "Top Left": ("left", "top"), "Top Center": ("center", "top"), "Top Right": ("right", "top"),
    "Center": ("center", "center"), "Bottom Left": ("left", "bottom"),
    "Bottom Center": ("center", "bottom"), "Bottom Right": ("right", "bottom"),
}


def _font(size: int, font_name: str = "Default"):
    size = max(8, min(int(size), 300))
    candidates = {
        "Default": ["DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "arial.ttf"],
        "Serif": ["DejaVuSerif.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", "times.ttf"],
        "Mono": ["DejaVuSansMono.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "consola.ttf"],
    }.get(font_name, ["DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"])
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _anchor(canvas: Image.Image, item: Image.Image, position: str, padding: int = 20) -> tuple[int, int]:
    horizontal, vertical = POSITIONS.get(position, POSITIONS["Bottom Right"])
    x = padding if horizontal == "left" else (canvas.width - item.width) // 2 if horizontal == "center" else canvas.width - item.width - padding
    y = padding if vertical == "top" else (canvas.height - item.height) // 2 if vertical == "center" else canvas.height - item.height - padding
    return max(0, x), max(0, y)


from PIL import ImageColor


def apply_watermark(
    source: Image.Image, *, text: str = "", logo_bytes: bytes | None = None,
    font_size: int = 36, font_name: str = "Default", color: str = "#FFFFFF",
    opacity: int = 35, rotation: int = 0, position: str = "Bottom Right",
    tiled: bool = False, logo_scale: float = 0.2, logo_position: str | None = None,
) -> tuple[Image.Image, str]:
    if not text.strip() and not logo_bytes:
        raise ValueError("Tambahkan teks watermark atau unggah logo.")
    opacity = max(5, min(int(opacity), 90))
    rotation = max(-180, min(int(rotation), 180))
    base = source.convert("RGBA")
    if text.strip():
        if tiled:
            stamp = _font(font_size, font_name)
            probe = Image.new("RGBA", (1, 1))
            d = ImageDraw.Draw(probe)
            box = d.textbbox((0, 0), text.strip(), font=stamp)
            tile = Image.new("RGBA", (max(100, box[2] - box[0] + 110), max(70, box[3] - box[1] + 100)), (0, 0, 0, 0))
            ImageDraw.Draw(tile).text((35, 30), text.strip(), font=stamp, fill=(*ImageColor.getrgb(color), int(opacity * 255 / 100)))
            tile = tile.rotate(rotation or 35, expand=True, resample=Image.Resampling.BICUBIC)
            pattern = Image.new("RGBA", base.size, (0, 0, 0, 0))
            step_x, step_y = max(tile.width + 30, 1), max(tile.height + 30, 1)
            for y in range(-tile.height, base.height + tile.height, step_y):
                offset = step_x // 2 if (y // step_y) % 2 else 0
                for x in range(-tile.width + offset, base.width + tile.width, step_x):
                    pattern.paste(tile, (x, y), tile)
            base = Image.alpha_composite(base, pattern)
        else:
            stamp_bounds = ImageDraw.Draw(Image.new("RGBA", (1,1))).textbbox((0,0), text.strip(), font=_font(font_size, font_name))
            stamp = Image.new("RGBA", (max(1, stamp_bounds[2] + 24), max(1, stamp_bounds[3] + 24)), (0,0,0,0))
            ImageDraw.Draw(stamp).text((12,12), text.strip(), font=_font(font_size, font_name), fill=(*ImageColor.getrgb(color), int(opacity * 255 / 100)))
            if rotation:
                stamp = stamp.rotate(rotation, expand=True, resample=Image.Resampling.BICUBIC)
            x, y = _anchor(base, stamp, position)
            layer = Image.new("RGBA", base.size, (0,0,0,0))
            layer.alpha_composite(stamp, (x, y))
            base = Image.alpha_composite(base, layer)
    if logo_bytes:
        try:
            logo = Image.open(io.BytesIO(logo_bytes)).convert("RGBA")
        except Exception as exc:
            raise ValueError("Logo tidak valid. Gunakan file PNG yang dapat dibuka.") from exc
        max_w = max(24, int(base.width * max(0.05, min(float(logo_scale), 0.6))))
        ratio = min(max_w / logo.width, (base.height * 0.6) / logo.height)
        logo = logo.resize((max(1, int(logo.width * ratio)), max(1, int(logo.height * ratio))), Image.Resampling.LANCZOS)
        alpha = logo.getchannel("A").point(lambda p: int(p * opacity / 100))
        logo.putalpha(alpha)
        if rotation:
            logo = logo.rotate(rotation, expand=True, resample=Image.Resampling.BICUBIC)
        x, y = _anchor(base, logo, logo_position or position)
        layer = Image.new("RGBA", base.size, (0,0,0,0))
        layer.alpha_composite(logo, (x, y))
        base = Image.alpha_composite(base, layer)
    return base.convert("RGB"), "text+logo" if text.strip() and logo_bytes else "text" if text.strip() else "logo"


def encode_jpeg(image: Image.Image) -> bytes:
    buf = io.BytesIO()
    image.convert("RGB").save(buf, format="JPEG", quality=94, optimize=True)
    return buf.getvalue()
