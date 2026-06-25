"""Congestion indicator bar with sparkline trend."""
from __future__ import annotations

from textual.widget import Widget
from textual.app import RenderResult
from rich.text import Text

from ...state.congestion import CongestionState


class CongestionBar(Widget):
    DEFAULT_CSS = """
    CongestionBar {
        height: 1;
        dock: bottom;
    }
    """

    def __init__(self, congestion: CongestionState, camera_id: str, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self._congestion = congestion
        self._camera_id = camera_id

    def render(self) -> RenderResult:
        bar = self._congestion.bar(self._camera_id)
        label = self._congestion.label(self._camera_id)
        spark = self._congestion.sparkline(self._camera_id)
        last = self._congestion.last_changed_str(self._camera_id)
        score = self._congestion.latest(self._camera_id)

        color_map = {
            "QUIET": "green",
            "MOVING": "cyan",
            "BUSY": "yellow",
            "HEAVY": "red",
        }
        color = color_map.get(label, "white")

        t = Text()
        t.append(f"[{bar}] ", style=color)
        t.append(label, style=f"bold {color}")
        t.append(f"  {spark}  ", style="dim")
        t.append(f"changed {last}", style="dim")
        t.append(f"  score:{score:.3f}", style="dim")
        return t

    def refresh_for(self, camera_id: str) -> None:
        self._camera_id = camera_id
        self.refresh()
