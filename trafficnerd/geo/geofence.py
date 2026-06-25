"""Ray-casting polygon containment test and interactive draw-mode state machine."""
from __future__ import annotations

from dataclasses import dataclass, field


def point_in_polygon(px: float, py: float, polygon: list[tuple[float, float]]) -> bool:
    """Ray-casting algorithm — returns True if (px, py) is inside the polygon."""
    n = len(polygon)
    if n < 3:
        return False
    inside = False
    x, y = px, py
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


@dataclass
class DrawState:
    """Mutable cursor + vertex list for geofence draw mode."""

    vertices: list[tuple[int, int]] = field(default_factory=list)
    cursor_col: int = 0
    cursor_row: int = 0
    active: bool = False

    def start(self, col: int, row: int) -> None:
        self.vertices = []
        self.cursor_col = col
        self.cursor_row = row
        self.active = True

    def move(self, dcol: int, drow: int) -> None:
        self.cursor_col += dcol
        self.cursor_row += drow

    def drop_vertex(self) -> None:
        self.vertices.append((self.cursor_col, self.cursor_row))

    def close(self) -> list[tuple[int, int]]:
        """Close the polygon and return vertices. Resets draw state."""
        verts = list(self.vertices)
        self.vertices = []
        self.active = False
        return verts

    def cancel(self) -> None:
        self.vertices = []
        self.active = False
