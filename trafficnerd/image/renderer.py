"""Camera image rendering — inline protocol (iTerm2/Kitty) with block-art fallback."""
from __future__ import annotations

import base64
import io
import os
from typing import Optional

from rich.text import Text
from rich.console import Console, ConsoleOptions
from rich.segment import Segment

from .palette import apply_palette

try:
    from PIL import Image
    _PIL_AVAILABLE = True
except ImportError:
    _PIL_AVAILABLE = False


# ── Protocol detection ────────────────────────────────────────────────────────

def _detect_protocol() -> Optional[str]:
    """Return 'iterm2', 'kitty', or None based on current terminal."""
    if os.environ.get("KITTY_WINDOW_ID"):
        return "kitty"
    if os.environ.get("WT_SESSION"):          # Windows Terminal
        return "iterm2"
    if os.environ.get("TERM_PROGRAM") in ("iTerm.app", "WezTerm"):
        return "iterm2"
    if os.environ.get("ITERM_SESSION_ID"):
        return "iterm2"
    return None


INLINE_PROTOCOL: Optional[str] = _detect_protocol()


# ── Inline protocol renderable ────────────────────────────────────────────────

class _InlineImageRenderable:
    """Rich renderable that emits an inline terminal image escape sequence."""

    def __init__(self, image_bytes: bytes, cols: int, rows: int, protocol: str) -> None:
        self._bytes = image_bytes
        self._cols = cols
        self._rows = rows
        self._protocol = protocol

    def __rich_console__(self, console: Console, options: ConsoleOptions):
        if self._protocol == "iterm2":
            yield from self._iterm2()
        elif self._protocol == "kitty":
            yield from self._kitty()

    def _iterm2(self):
        b64 = base64.b64encode(self._bytes).decode()
        # OSC 1337 — iTerm2 inline image. Supported by WT, WezTerm, iTerm2.
        seq = (
            f"\033]1337;File=inline=1;"
            f"width={self._cols};"
            f"height={self._rows};"
            f"preserveAspectRatio=0:{b64}\a"
        )
        yield Segment(seq)

    def _kitty(self):
        # Kitty graphics protocol — chunked base64, format=100 (PNG)
        from io import BytesIO
        if _PIL_AVAILABLE:
            img = Image.open(BytesIO(self._bytes))
            buf = BytesIO()
            img.save(buf, format="PNG")
            raw = buf.getvalue()
        else:
            raw = self._bytes
        b64 = base64.b64encode(raw).decode()
        CHUNK = 4096
        chunks = [b64[i:i+CHUNK] for i in range(0, len(b64), CHUNK)]
        for i, chunk in enumerate(chunks):
            more = 1 if i < len(chunks) - 1 else 0
            if i == 0:
                seq = f"\033_Ga=T,f=100,c={self._cols},r={self._rows},m={more};{chunk}\033\\"
            else:
                seq = f"\033_Gm={more};{chunk}\033\\"
            yield Segment(seq)


# ── Public API ────────────────────────────────────────────────────────────────

def image_to_rich(
    image_bytes: bytes,
    cols: int,
    rows: int,
    palette_id: str = "greyscale",
) -> object:
    """Return the best renderable for the current terminal.

    Returns an inline-protocol renderable when the terminal supports it,
    otherwise falls back to Unicode half-block art.
    """
    if not image_bytes:
        return placeholder_art(cols, rows)

    if INLINE_PROTOCOL and palette_id == "greyscale":
        # Palette modes only work with block art (protocol renders the raw JPEG)
        return _InlineImageRenderable(image_bytes, cols, rows, INLINE_PROTOCOL)

    return image_to_block_art(image_bytes, cols, rows, palette_id)


def image_to_block_art(
    image_bytes: bytes,
    cols: int,
    rows: int,
    palette_id: str = "greyscale",
) -> Text:
    """Convert image bytes to Rich Text block art (▀ half-block, per-pixel color)."""
    if not _PIL_AVAILABLE or not image_bytes:
        return Text("[ no image ]", style="dim")
    try:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        # LANCZOS downscale — best quality for reducing resolution
        img = img.resize((cols, rows * 2), Image.LANCZOS)
        pixels = img.load()
        assert pixels is not None
        text = Text(no_wrap=True)
        for row in range(rows):
            for col in range(cols):
                upper = apply_palette(pixels[col, row * 2], palette_id)
                lower = apply_palette(pixels[col, row * 2 + 1], palette_id)
                text.append(
                    "▀",
                    style=(
                        f"rgb({upper[0]},{upper[1]},{upper[2]}) "
                        f"on rgb({lower[0]},{lower[1]},{lower[2]})"
                    ),
                )
            text.append("\n")
        return text
    except Exception as e:
        return Text(f"[ render error: {e} ]", style="red")


def placeholder_art(cols: int, rows: int, message: str = "Loading…") -> Text:
    text = Text(no_wrap=True)
    mid_row = rows // 2
    mid_start = max(0, (cols - len(message)) // 2)
    for row in range(rows):
        if row == mid_row:
            text.append(" " * mid_start)
            text.append(message, style="bold white on rgb(40,40,40)")
            text.append(" " * max(0, cols - mid_start - len(message)), style="on rgb(40,40,40)")
        else:
            text.append("▀" * cols, style="rgb(30,30,30) on rgb(20,20,20)")
        text.append("\n")
    return text
