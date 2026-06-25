"""GraphScreen: Braille force-directed camera network graph."""
from __future__ import annotations

from typing import Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widget import Widget
from textual.widgets import Header, Footer, Label
from textual.app import RenderResult
from textual import work
from rich.text import Text

from ...api.models import Camera
from ...geo import graph as geo_graph
from ...state.congestion import CongestionState

CONGESTION_COLORS = {
    "low": "#4488FF",
    "mid": "#FFDD00",
    "high": "#FF3300",
}


class GraphCanvas(Widget):
    DEFAULT_CSS = """
    GraphCanvas {
        width: 1fr;
        height: 1fr;
        background: #000000;
    }
    """

    def __init__(self, cameras: list[Camera], congestion: CongestionState, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self._cameras = cameras
        self._congestion = congestion
        self._positions: list[tuple[float, float]] = []
        self._edges: list[tuple[int, int]] = []
        self._lines: list[str] = []
        self._ready = False

    def on_mount(self) -> None:
        self._compute()

    @work(thread=True)
    def _compute(self) -> None:
        if not self._cameras:
            return
        # Use a subset for performance (max 300 cameras for graph)
        cameras = self._cameras[:300]
        edges = geo_graph.build_edges(cameras)
        positions = geo_graph.fruchterman_reingold(len(cameras), edges, iterations=60)
        self._positions = positions
        self._edges = edges
        self._cameras = cameras
        self._ready = True
        self.call_from_thread(self.refresh)

    def render(self) -> RenderResult:
        w, h = self.size.width, self.size.height
        if w <= 0 or h <= 0:
            return Text()
        if not self._ready:
            return Text("Computing graph layout…", style="dim")

        lines = geo_graph.render_braille(self._positions, self._edges, w, h)
        # Overlay congestion colors on node positions
        text = Text(no_wrap=True)
        for row_idx, line in enumerate(lines):
            for col_idx, ch in enumerate(line):
                # Check if any camera node is near this cell
                style = "dim white"
                for i, (nx, ny) in enumerate(self._positions):
                    nc = int(nx * (w - 1))
                    nr = int(ny * (h - 1))
                    if abs(nc // 2 - col_idx) <= 1 and abs(nr // 4 - row_idx) <= 1:
                        score = self._congestion.latest(self._cameras[i].id)
                        if score > 0.1:
                            style = "bright_red"
                        elif score > 0.05:
                            style = "bright_yellow"
                        else:
                            style = "bright_blue"
                        break
                text.append(ch, style=style)
            text.append("\n")
        return text


class GraphScreen(Screen):
    BINDINGS = [
        Binding("q", "go_back", "Back", show=True),
        Binding("escape", "go_back", "Back", show=False),
        Binding("r", "recompute", "Recompute", show=True),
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

    def compose(self) -> ComposeResult:
        yield Header()
        n = min(len(self._cameras), 300)
        yield Label(
            f"[bold]Camera Network[/bold] — {n} cameras, 300m edge threshold  "
            f"[dim](Braille force-directed layout)[/dim]"
        )
        yield GraphCanvas(self._cameras, self._congestion, id="graph-canvas")
        yield Footer()

    def action_go_back(self) -> None:
        self.dismiss()

    def action_recompute(self) -> None:
        self.query_one("#graph-canvas", GraphCanvas)._ready = False
        self.query_one("#graph-canvas", GraphCanvas)._compute()
        self.notify("Recomputing graph…")
