"""Radar sweep startup animation (~30fps)."""
from __future__ import annotations

import math
from typing import Callable, Optional

from textual.widget import Widget
from textual.app import RenderResult
from rich.text import Text

BLOCK_CHARS = " ░▒▓█"
SWEEP_SPEED = 0.12  # radians per frame


class RadarSweep(Widget):
    DEFAULT_CSS = """
    RadarSweep {
        width: 1fr;
        height: 1fr;
        background: #000000;
    }
    """

    def __init__(self, on_complete: Optional[Callable[[], None]] = None, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self._angle = 0.0
        self._revealed: set[tuple[int, int]] = set()
        self._camera_cells: list[tuple[int, int]] = []
        self._complete = False
        self._on_complete = on_complete
        self._revolutions = 0
        self._max_revolutions = 2

    def on_mount(self) -> None:
        self.set_interval(1 / 30, self._tick)

    def set_camera_cells(self, cells: list[tuple[int, int]]) -> None:
        self._camera_cells = cells

    def _tick(self) -> None:
        if self._complete:
            return
        self._angle += SWEEP_SPEED
        if self._angle >= 2 * math.pi:
            self._angle -= 2 * math.pi
            self._revolutions += 1
            if self._revolutions >= self._max_revolutions:
                self._complete = True
                if self._on_complete:
                    self._on_complete()
        # Reveal camera cells the sweep passes over
        w, h = self.size.width, self.size.height
        cx, cy = w / 2, h / 2
        for col, row in self._camera_cells:
            cell_angle = math.atan2(row - cy, col - cx) + math.pi
            diff = (self._angle - cell_angle) % (2 * math.pi)
            if diff < 0.3:
                self._revealed.add((col, row))
        self.refresh()

    def render(self) -> RenderResult:
        w, h = self.size.width, self.size.height
        if w <= 0 or h <= 0:
            return Text()
        cx, cy = w / 2.0, h / 2.0
        text = Text(no_wrap=True)
        for row in range(h):
            for col in range(w):
                dx, dy = col - cx, row - cy
                cell_angle = math.atan2(dy, dx) + math.pi
                diff = (self._angle - cell_angle) % (2 * math.pi)
                # Sweep trail fades over ~1 radian
                trail = max(0.0, 1.0 - diff / 1.0) if diff < 1.0 else 0.0
                is_revealed = (col, row) in self._revealed
                is_camera = (col, row) in self._camera_cells
                if is_camera and is_revealed:
                    text.append("●", style="bright_green")
                elif is_camera and trail > 0.2:
                    text.append("○", style="green")
                elif trail > 0:
                    intensity = int(trail * 4)
                    char = BLOCK_CHARS[intensity]
                    g = int(trail * 180)
                    text.append(char, style=f"rgb(0,{g},0)")
                else:
                    text.append(" ")
            text.append("\n")
        return text
