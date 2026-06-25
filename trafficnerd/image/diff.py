"""Congestion scoring via per-pixel image diff, and ghost-mode overlay."""
from __future__ import annotations

import io
from typing import Optional

try:
    from PIL import Image, ImageChops
    _PIL_AVAILABLE = True
except ImportError:
    _PIL_AVAILABLE = False


def congestion_score(img_bytes_a: bytes, img_bytes_b: bytes) -> float:
    """Return mean absolute pixel difference in [0.0, 1.0] between two JPEG frames."""
    if not _PIL_AVAILABLE or not img_bytes_a or not img_bytes_b:
        return 0.0
    try:
        img_a = Image.open(io.BytesIO(img_bytes_a)).convert("L")
        img_b = Image.open(io.BytesIO(img_bytes_b)).convert("L")
        if img_a.size != img_b.size:
            img_b = img_b.resize(img_a.size, Image.LANCZOS)
        diff = ImageChops.difference(img_a, img_b)
        pixels = list(diff.getdata())
        return sum(pixels) / (255.0 * len(pixels)) if pixels else 0.0
    except Exception:
        return 0.0


def ghost_diff(
    today_bytes: bytes,
    yesterday_bytes: bytes,
    width: int,
    height: int,
) -> Optional[bytes]:
    """Return PNG bytes of the diff image (changed pixels highlighted, unchanged faded)."""
    if not _PIL_AVAILABLE:
        return None
    try:
        today = Image.open(io.BytesIO(today_bytes)).convert("RGB")
        yesterday = Image.open(io.BytesIO(yesterday_bytes)).convert("RGB")
        if today.size != yesterday.size:
            yesterday = yesterday.resize(today.size, Image.LANCZOS)
        diff = ImageChops.difference(today, yesterday)
        # Blend: highlight diff, fade unchanged
        result = Image.blend(yesterday.convert("RGBA"), today.convert("RGBA"), alpha=0.3)
        diff_rgba = diff.convert("RGBA")
        result = ImageChops.lighter(result, diff_rgba)
        buf = io.BytesIO()
        result.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        return None
