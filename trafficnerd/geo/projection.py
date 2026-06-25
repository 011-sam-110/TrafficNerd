"""Project GPS coordinates onto a terminal character grid."""
from __future__ import annotations

from dataclasses import dataclass

# Bounding box covering Greater London
LAT_MIN = 51.28
LAT_MAX = 51.69
LON_MIN = -0.51
LON_MAX = 0.33


@dataclass(frozen=True)
class GridCell:
    col: int
    row: int


def project(lat: float, lon: float, cols: int, rows: int) -> GridCell:
    """Map a GPS coordinate to a terminal (col, row) cell within a cols×rows grid."""
    col = int((lon - LON_MIN) / (LON_MAX - LON_MIN) * (cols - 1))
    row = int((LAT_MAX - lat) / (LAT_MAX - LAT_MIN) * (rows - 1))
    col = max(0, min(cols - 1, col))
    row = max(0, min(rows - 1, row))
    return GridCell(col=col, row=row)


def unproject(col: int, row: int, cols: int, rows: int) -> tuple[float, float]:
    """Inverse of project — returns (lat, lon)."""
    lon = LON_MIN + col / max(1, cols - 1) * (LON_MAX - LON_MIN)
    lat = LAT_MAX - row / max(1, rows - 1) * (LAT_MAX - LAT_MIN)
    return lat, lon


class MapViewport:
    """Pan/zoom state for MapScreen."""

    def __init__(self, cols: int, rows: int) -> None:
        self.cols = cols
        self.rows = rows
        # Offset in grid cells (pan)
        self.offset_col = 0
        self.offset_row = 0
        self.zoom = 1.0  # 1.0 = fit London; >1 zooms in

    def pan(self, dcol: int, drow: int) -> None:
        step = max(1, int(3 / self.zoom))
        self.offset_col += dcol * step
        self.offset_row += drow * step

    def zoom_in(self) -> None:
        self.zoom = min(8.0, self.zoom * 1.5)

    def zoom_out(self) -> None:
        self.zoom = max(0.5, self.zoom / 1.5)

    def world_to_screen(self, col: int, row: int) -> tuple[int, int] | None:
        """Return screen (col, row) for a world grid cell, or None if off-screen."""
        center_col = self.cols // 2
        center_row = self.rows // 2
        sc = int((col - self.offset_col - self.cols / 2 / self.zoom) * self.zoom + center_col)
        sr = int((row - self.offset_row - self.rows / 2 / self.zoom) * self.zoom + center_row)
        if 0 <= sc < self.cols and 0 <= sr < self.rows:
            return sc, sr
        return None

    def project_camera(
        self, lat: float, lon: float, world_cols: int, world_rows: int
    ) -> tuple[int, int] | None:
        cell = project(lat, lon, world_cols, world_rows)
        return self.world_to_screen(cell.col, cell.row)
