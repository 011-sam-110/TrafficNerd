"""SituationRoomScreen: four-quadrant ops dashboard."""
from __future__ import annotations

from typing import Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import Header, Footer, Label
from textual.containers import Grid, Horizontal, Vertical
from textual import work
from rich.text import Text

from ..widgets.disruption_feed import DisruptionFeed
from ..widgets.tube_strip import TubeStrip
from ...api.models import Camera, Disruption, TubeLineStatus
from ...state.congestion import CongestionState
from ...state.favourites import FavouritesState

DIRECTOR_DWELL = 15.0
REFRESH_INTERVAL = 30.0


class SituationRoomScreen(Screen):
    """Single-screen dashboard: map + grid + disruptions + tube status."""

    BINDINGS = [
        Binding("q", "go_back", "Back", show=True),
        Binding("escape", "go_back", "Back", show=False),
        Binding("D", "toggle_director", "Director Mode", show=True),
        Binding("space", "freeze_director", "Freeze", show=False),
        Binding("r", "refresh_all", "Refresh", show=True),
    ]

    CSS = """
    SituationRoomScreen {
        background: #0a0a0a;
    }
    #situation-grid {
        grid-size: 2 2;
        grid-rows: 1fr 1fr;
        grid-columns: 1fr 1fr;
        height: 1fr;
    }
    .quad-label {
        color: #FF8800;
        text-style: bold;
        height: 1;
        padding: 0 1;
    }
    """

    def __init__(
        self,
        cameras: list[Camera],
        disruptions: Optional[list[Disruption]] = None,
        tube_statuses: Optional[list[TubeLineStatus]] = None,
        congestion: Optional[CongestionState] = None,
        favourites: Optional[FavouritesState] = None,
        **kwargs: object,
    ) -> None:
        super().__init__(**kwargs)
        self._cameras = cameras
        self._disruptions = disruptions or []
        self._tube_statuses = tube_statuses or []
        self._congestion = congestion or CongestionState()
        self._favourites = favourites or FavouritesState()
        self._director_active = False
        self._director_frozen = False
        self._director_camera_idx = 0
        self._director_timer = None

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Label("", id="director-bar")
        with Grid(id="situation-grid"):
            # Top-left: mini map (ASCII)
            with Vertical():
                yield Label("◈ LIVE MAP", classes="quad-label")
                yield self._make_mini_map()
            # Top-right: camera grid
            with Vertical():
                yield Label("◈ CAMERA GRID", classes="quad-label")
                yield self._make_mini_grid()
            # Bottom-left: disruptions
            with Vertical():
                yield Label("◈ DISRUPTIONS", classes="quad-label")
                yield DisruptionFeed(self._disruptions, id="sit-disruptions")
            # Bottom-right: tube status
            with Vertical():
                yield Label("◈ TUBE STATUS", classes="quad-label")
                yield TubeStrip(self._tube_statuses, id="sit-tube")
        yield Footer()

    def _make_mini_map(self) -> Label:
        """Simple ASCII mini-map placeholder (full MapScreen is separate)."""
        from ..widgets.heatmap import glyph_char, glyph_style
        from ...geo.projection import project
        COLS, ROWS = 60, 18
        grid = [[" "] * COLS for _ in range(ROWS)]
        for cam in self._cameras:
            cell = project(cam.lat, cam.lon, COLS, ROWS)
            grid[cell.row][cell.col] = glyph_char(cam)
        lines = ["".join(row) for row in grid]
        text = "\n".join(lines)
        return Label(text, id="mini-map")

    def _make_mini_grid(self) -> Label:
        """Placeholder label; real image grid uses separate GridScreen."""
        group_cams = self._get_director_group()[:4]
        names = "\n".join(
            f"  {'▶' if i == self._director_camera_idx else ' '} {c.common_name}"
            for i, c in enumerate(group_cams)
        )
        return Label(names or "[dim]No cameras[/dim]", id="mini-grid")

    def _get_director_group(self) -> list[Camera]:
        groups = self._favourites.group_names()
        if groups:
            ids = self._favourites.get_group(groups[0])
            cams = [c for c in self._cameras if c.id in ids]
            if cams:
                return cams
        return self._cameras[:9]

    def action_go_back(self) -> None:
        self.dismiss()

    def action_toggle_director(self) -> None:
        self._director_active = not self._director_active
        if self._director_active:
            self._director_frozen = False
            self._director_timer = self.set_interval(DIRECTOR_DWELL, self._director_cut)
            self._update_director_bar()
        else:
            if self._director_timer:
                self._director_timer.stop()
            self.query_one("#director-bar", Label).update("")

    def action_freeze_director(self) -> None:
        if not self._director_active:
            return
        self._director_frozen = not self._director_frozen
        self._update_director_bar()

    def _director_cut(self) -> None:
        if self._director_frozen or not self._director_active:
            return
        group = self._get_director_group()
        if not group:
            return
        # Pick camera with highest congestion score
        scores = [(self._congestion.latest(c.id), i, c) for i, c in enumerate(group)]
        scores.sort(reverse=True)
        self._director_camera_idx = scores[0][1]
        self._update_director_bar()

    def _update_director_bar(self) -> None:
        group = self._get_director_group()
        if not group or not self._director_active:
            self.query_one("#director-bar", Label).update("")
            return
        cam = group[self._director_camera_idx % len(group)]
        frozen = " [bold yellow]FROZEN[/bold yellow]" if self._director_frozen else ""
        self.query_one("#director-bar", Label).update(
            f"[bold green]AUTO ▶[/bold green] cutting in {DIRECTOR_DWELL:.0f}s — "
            f"{len(group)} cameras in rotation — "
            f"[cyan]{cam.common_name}[/cyan]{frozen}"
        )

    def action_refresh_all(self) -> None:
        self.notify("Refreshing all feeds…")
        self.set_interval(0.1, self._do_refresh, repeat=1)

    def _do_refresh(self) -> None:
        pass  # Full implementation refreshes each quadrant's data sources
