"""MapScreen: ASCII London map with all cameras plotted + heatmap + geofence draw."""
from __future__ import annotations

from typing import Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widget import Widget
from textual.widgets import Header, Footer, Label
from textual.app import RenderResult
from rich.text import Text

from ...api.models import Camera
from ...geo.projection import project, MapViewport
from ...geo.geofence import DrawState, point_in_polygon
from ...state.congestion import CongestionState
from ..widgets.heatmap import glyph_char, glyph_style

# World grid resolution (before viewport transform)
WORLD_COLS = 200
WORLD_ROWS = 80


class MapCanvas(Widget):
    DEFAULT_CSS = """
    MapCanvas {
        width: 1fr;
        height: 1fr;
    }
    """

    def __init__(
        self,
        cameras: list[Camera],
        congestion: CongestionState,
        **kwargs: object,
    ) -> None:
        super().__init__(**kwargs)
        self._cameras = cameras
        self._congestion = congestion
        self._viewport: Optional[MapViewport] = None
        self._draw = DrawState()
        self._selected: Optional[int] = None  # camera index

    def on_mount(self) -> None:
        w, h = self.size.width, self.size.height
        self._viewport = MapViewport(w, h)

    def on_resize(self, event: object) -> None:
        w, h = self.size.width, self.size.height
        self._viewport = MapViewport(w, h)
        self.refresh()

    def render(self) -> RenderResult:
        w, h = self.size.width, self.size.height
        if w <= 0 or h <= 0 or self._viewport is None:
            return Text()

        # Build blank char/style grid
        chars: list[list[str]] = [[" "] * w for _ in range(h)]
        styles: list[list[str]] = [["dim"] * w for _ in range(h)]

        # Plot cameras
        for cam in self._cameras:
            result = self._viewport.project_camera(cam.lat, cam.lon, WORLD_COLS, WORLD_ROWS)
            if result is None:
                continue
            sc, sr = result
            glyph = glyph_char(cam)
            style = glyph_style(cam, self._congestion)
            chars[sr][sc] = glyph
            styles[sr][sc] = style

        # Draw geofence vertices
        for vc, vr in self._draw.vertices:
            if 0 <= vc < w and 0 <= vr < h:
                chars[vr][vc] = "+"
                styles[vr][vc] = "bold yellow"

        # Cursor (draw mode)
        if self._draw.active:
            cc, cr = self._draw.cursor_col, self._draw.cursor_row
            if 0 <= cc < w and 0 <= cr < h:
                chars[cr][cc] = "█"
                styles[cr][cc] = "blink yellow"

        text = Text(no_wrap=True)
        for row in range(h):
            for col in range(w):
                text.append(chars[row][col], style=styles[row][col])
            text.append("\n")
        return text

    def pan(self, dcol: int, drow: int) -> None:
        if self._viewport:
            self._viewport.pan(dcol, drow)
            self.refresh()

    def zoom(self, delta: int) -> None:
        if self._viewport:
            if delta > 0:
                self._viewport.zoom_in()
            else:
                self._viewport.zoom_out()
            self.refresh()

    def start_draw(self) -> None:
        w, h = self.size.width, self.size.height
        self._draw.start(w // 2, h // 2)
        self.refresh()

    def draw_move(self, dcol: int, drow: int) -> None:
        self._draw.move(dcol, drow)
        self.refresh()

    def draw_vertex(self) -> None:
        self._draw.drop_vertex()
        self.refresh()

    def draw_close(self) -> list[Camera]:
        verts = self._draw.close()
        if len(verts) < 3 or self._viewport is None:
            self.refresh()
            return []
        # Convert screen vertices back to world coords; test cameras
        from ...geo.projection import unproject
        w, h = self.size.width, self.size.height
        world_verts = []
        for vc, vr in verts:
            lat, lon = unproject(vc, vr, WORLD_COLS, WORLD_ROWS)
            world_verts.append((lon, lat))  # (x=lon, y=lat) for ray-casting
        selected = []
        for cam in self._cameras:
            if point_in_polygon(cam.lon, cam.lat, world_verts):
                selected.append(cam)
        self.refresh()
        return selected


class MapScreen(Screen):
    BINDINGS = [
        Binding("q", "go_back", "Back", show=True),
        Binding("escape", "go_back", "Back", show=False),
        Binding("up", "pan_up", "Pan ↑", show=False),
        Binding("down", "pan_down", "Pan ↓", show=False),
        Binding("left", "pan_left", "Pan ←", show=False),
        Binding("right", "pan_right", "Pan →", show=False),
        Binding("plus", "zoom_in", "+", show=True),
        Binding("minus", "zoom_out", "-", show=True),
        Binding("d", "draw_mode", "Draw", show=True),
        Binding("space", "draw_vertex", "Vertex", show=False),
        Binding("enter", "draw_close", "Close", show=False),
        Binding("escape", "draw_cancel", "Cancel", show=False),
    ]

    def __init__(
        self,
        cameras: list[Camera],
        congestion: Optional[CongestionState] = None,
        **kwargs: object,
    ) -> None:
        super().__init__(**kwargs)
        self._cameras = cameras
        self._congestion = congestion or CongestionState()
        self._draw_mode = False

    def compose(self) -> ComposeResult:
        yield Header()
        yield Label("", id="map-status")
        yield MapCanvas(self._cameras, self._congestion, id="map-canvas")
        yield Footer()

    def _status(self, msg: str) -> None:
        self.query_one("#map-status", Label).update(msg)

    def action_pan_up(self) -> None:
        if self._draw_mode:
            self.query_one("#map-canvas", MapCanvas).draw_move(0, -1)
        else:
            self.query_one("#map-canvas", MapCanvas).pan(0, -1)

    def action_pan_down(self) -> None:
        if self._draw_mode:
            self.query_one("#map-canvas", MapCanvas).draw_move(0, 1)
        else:
            self.query_one("#map-canvas", MapCanvas).pan(0, 1)

    def action_pan_left(self) -> None:
        if self._draw_mode:
            self.query_one("#map-canvas", MapCanvas).draw_move(-1, 0)
        else:
            self.query_one("#map-canvas", MapCanvas).pan(-1, 0)

    def action_pan_right(self) -> None:
        if self._draw_mode:
            self.query_one("#map-canvas", MapCanvas).draw_move(1, 0)
        else:
            self.query_one("#map-canvas", MapCanvas).pan(1, 0)

    def action_zoom_in(self) -> None:
        self.query_one("#map-canvas", MapCanvas).zoom(1)

    def action_zoom_out(self) -> None:
        self.query_one("#map-canvas", MapCanvas).zoom(-1)

    def action_go_back(self) -> None:
        self.dismiss()

    def action_draw_mode(self) -> None:
        self._draw_mode = True
        self.query_one("#map-canvas", MapCanvas).start_draw()
        self._status("[bold yellow]Draw mode:[/bold yellow] arrows=move  space=vertex  enter=close  esc=cancel")

    def action_draw_vertex(self) -> None:
        if self._draw_mode:
            self.query_one("#map-canvas", MapCanvas).draw_vertex()

    def action_draw_close(self) -> None:
        if not self._draw_mode:
            return
        selected = self.query_one("#map-canvas", MapCanvas).draw_close()
        self._draw_mode = False
        if selected:
            self._status(f"[green]{len(selected)}[/green] cameras selected in polygon")
            # Open grid with selected cameras
            from .grid import GridScreen
            self.app.push_screen(GridScreen(selected[:9]))
        else:
            self._status("No cameras inside polygon")

    def action_draw_cancel(self) -> None:
        self._draw_mode = False
        self.query_one("#map-canvas", MapCanvas)._draw.cancel()
        self.query_one("#map-canvas", MapCanvas).refresh()
        self._status("")

    def update_congestion(self, congestion: CongestionState) -> None:
        self._congestion = congestion
        self.query_one("#map-canvas", MapCanvas)._congestion = congestion
        self.query_one("#map-canvas", MapCanvas).refresh()
