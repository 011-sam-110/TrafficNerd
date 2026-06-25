"""Heatmap overlay: congestion-graded glyph colors for MapScreen."""
from __future__ import annotations

from ...state.congestion import CongestionState
from ...api.models import Camera


def glyph_style(camera: Camera, congestion: CongestionState) -> str:
    """Return a Rich style string for a camera glyph based on congestion score."""
    if not camera.available:
        return "dim white"
    if camera.disruption_nearby:
        return "bold red"
    color = congestion.heatmap_color(camera.id)
    return color


def glyph_char(camera: Camera) -> str:
    if not camera.available:
        return "○"
    if camera.disruption_nearby:
        return "!"
    return "●"
