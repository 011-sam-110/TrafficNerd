"""Color grading functions for camera image rendering."""
from __future__ import annotations

from typing import Callable

RGB = tuple[int, int, int]
PaletteFunc = Callable[[RGB], RGB]

# ── palette implementations ──────────────────────────────────────────────────


def _greyscale(rgb: RGB) -> RGB:
    l = int(0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2])
    return (l, l, l)


def _phosphor(rgb: RGB) -> RGB:
    l = int(0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2])
    return (0, int(l * 0.85), 0)


def _thermal(rgb: RGB) -> RGB:
    l = int(0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2])
    t = l / 255.0
    if t < 0.33:
        r, g, b = 0, 0, int(t * 3 * 180)
    elif t < 0.66:
        r, g, b = int((t - 0.33) * 3 * 255), int((t - 0.33) * 3 * 140), 0
    else:
        r, g, b = 255, int((t - 0.66) * 3 * 255), 0
    return (min(255, r), min(255, g), min(255, b))


def _noir(rgb: RGB) -> RGB:
    l = int(0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2])
    # High-contrast: push toward pure black or white
    c = 255 if l > 128 else 0
    return (c, c, c)


PALETTES: dict[str, PaletteFunc] = {
    "greyscale": _greyscale,
    "phosphor": _phosphor,
    "thermal": _thermal,
    "noir": _noir,
}

PALETTE_ORDER = ["greyscale", "phosphor", "thermal", "noir"]

PALETTE_LABELS = {
    "greyscale": "Standard",
    "phosphor": "Night Vision",
    "thermal": "Thermal",
    "noir": "Film Noir",
}


def apply_palette(rgb: RGB, palette_id: str) -> RGB:
    fn = PALETTES.get(palette_id, PALETTES["greyscale"])
    return fn(rgb)


def next_palette(current: str) -> str:
    idx = PALETTE_ORDER.index(current) if current in PALETTE_ORDER else 0
    return PALETTE_ORDER[(idx + 1) % len(PALETTE_ORDER)]
