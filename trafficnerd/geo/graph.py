"""Camera proximity graph: 300m edge threshold + Braille Unicode rendering."""
from __future__ import annotations

import math
import random
from typing import TYPE_CHECKING

from .haversine import haversine

if TYPE_CHECKING:
    from ..api.models import Camera

EDGE_THRESHOLD_M = 300
ITERATIONS = 80
AREA = 1.0  # normalised simulation area

# Braille Unicode block: each char covers 2×4 dots
# Dot numbering (bit positions in the Unicode offset from U+2800):
# 0 1
# 2 3
# 4 5
# 6 7
_BRAILLE_BASE = 0x2800
_DOT_BIT = [0x01, 0x08, 0x02, 0x10, 0x04, 0x20, 0x40, 0x80]


def _set_braille_dot(grid: list[list[int]], px: int, py: int, cols: int, rows: int) -> None:
    """Set a single Braille dot at pixel (px, py). Each char = 2px wide, 4px tall."""
    char_col = px // 2
    char_row = py // 4
    if char_col < 0 or char_row < 0 or char_col >= cols or char_row >= rows:
        return
    dot_x = px % 2  # 0=left, 1=right
    dot_y = py % 4  # 0-3 top to bottom
    bit_index = dot_y * 2 + dot_x
    grid[char_row][char_col] |= _DOT_BIT[bit_index]


def _bresenham(x0: int, y0: int, x1: int, y1: int) -> list[tuple[int, int]]:
    points: list[tuple[int, int]] = []
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    while True:
        points.append((x0, y0))
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy
    return points


def build_edges(cameras: list[Camera]) -> list[tuple[int, int]]:
    """Return list of (i, j) index pairs for cameras within EDGE_THRESHOLD_M."""
    edges: list[tuple[int, int]] = []
    n = len(cameras)
    for i in range(n):
        for j in range(i + 1, n):
            if haversine(cameras[i].lat, cameras[i].lon, cameras[j].lat, cameras[j].lon) <= EDGE_THRESHOLD_M:
                edges.append((i, j))
    return edges


def fruchterman_reingold(
    n: int,
    edges: list[tuple[int, int]],
    width: float = AREA,
    height: float = AREA,
    iterations: int = ITERATIONS,
    seed: int = 42,
) -> list[tuple[float, float]]:
    """Fruchterman-Reingold force-directed layout. Returns normalised (x, y) in [0,1]."""
    rng = random.Random(seed)
    pos = [(rng.uniform(0.05, 0.95) * width, rng.uniform(0.05, 0.95) * height) for _ in range(n)]
    k = math.sqrt(width * height / max(1, n))

    def f_attract(d: float) -> float:
        return d * d / k

    def f_repel(d: float) -> float:
        return k * k / max(d, 0.001)

    temperature = width * 0.1
    cooling = temperature / (iterations + 1)

    for _ in range(iterations):
        disp = [(0.0, 0.0)] * n
        # Repulsion
        for i in range(n):
            for j in range(i + 1, n):
                dx = pos[i][0] - pos[j][0]
                dy = pos[i][1] - pos[j][1]
                dist = math.sqrt(dx * dx + dy * dy) or 0.001
                f = f_repel(dist) / dist
                disp[i] = (disp[i][0] + dx * f, disp[i][1] + dy * f)
                disp[j] = (disp[j][0] - dx * f, disp[j][1] - dy * f)
        # Attraction
        for i, j in edges:
            dx = pos[i][0] - pos[j][0]
            dy = pos[i][1] - pos[j][1]
            dist = math.sqrt(dx * dx + dy * dy) or 0.001
            f = f_attract(dist) / dist
            disp[i] = (disp[i][0] - dx * f, disp[i][1] - dy * f)
            disp[j] = (disp[j][0] + dx * f, disp[j][1] + dy * f)
        # Apply with temperature cap
        for i in range(n):
            dx, dy = disp[i]
            dist = math.sqrt(dx * dx + dy * dy) or 0.001
            factor = min(dist, temperature) / dist
            x = max(0.01, min(width - 0.01, pos[i][0] + dx * factor))
            y = max(0.01, min(height - 0.01, pos[i][1] + dy * factor))
            pos[i] = (x, y)
        temperature -= cooling

    # Normalise to [0, 1]
    xs = [p[0] for p in pos]
    ys = [p[1] for p in pos]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    xrange_ = max(xmax - xmin, 0.001)
    yrange_ = max(ymax - ymin, 0.001)
    return [((p[0] - xmin) / xrange_, (p[1] - ymin) / yrange_) for p in pos]


def render_braille(
    positions: list[tuple[float, float]],
    edges: list[tuple[int, int]],
    cols: int,
    rows: int,
    congestion_scores: dict[int, float] | None = None,
) -> list[str]:
    """Render graph into a list of strings (one per row) using Braille characters."""
    px_cols = cols * 2
    px_rows = rows * 4
    grid: list[list[int]] = [[0] * cols for _ in range(rows)]

    def to_px(nx: float, ny: float) -> tuple[int, int]:
        return int(nx * (px_cols - 1)), int(ny * (px_rows - 1))

    # Draw edges
    for i, j in edges:
        x0, y0 = to_px(*positions[i])
        x1, y1 = to_px(*positions[j])
        for px, py in _bresenham(x0, y0, x1, y1):
            _set_braille_dot(grid, px, py, cols, rows)

    # Draw nodes (3×3 dot cross)
    for idx, (nx, ny) in enumerate(positions):
        px_x, px_y = to_px(nx, ny)
        for dpx, dpy in [(-1, 0), (1, 0), (0, -1), (0, 1), (0, 0)]:
            _set_braille_dot(grid, px_x + dpx, px_y + dpy, cols, rows)

    lines: list[str] = []
    for row in grid:
        lines.append("".join(chr(_BRAILLE_BASE | cell) for cell in row))
    return lines
