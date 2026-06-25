"""Filterable, disruption-aware camera list widget."""
from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.widgets import ListView, ListItem, Label
from textual.reactive import reactive
from rich.text import Text

from ...api.models import Camera


class CameraListItem(ListItem):
    """Single row in the camera list."""

    def __init__(self, camera: Camera) -> None:
        super().__init__()
        self.camera = camera

    def render(self) -> Text:
        t = Text()
        if not self.camera.available:
            t.append("○ ", style="dim")
            t.append(self.camera.common_name, style="dim")
        else:
            if self.camera.disruption_nearby:
                t.append("! ", style="bold red")
            else:
                t.append("● ", style="green")
            t.append(self.camera.common_name)
        return t


class CameraList(ListView):
    """ListView with vim j/k navigation, real-time search filter, and disruption flags."""

    BINDINGS = [
        Binding("j", "cursor_down", "Down", show=False),
        Binding("k", "cursor_up", "Up", show=False),
        Binding("g", "scroll_home", "Top", show=False),
        Binding("G", "scroll_end", "Bottom", show=False),
    ]

    filter_text: reactive[str] = reactive("", layout=True)

    def __init__(self, cameras: list[Camera], **kwargs: object) -> None:
        super().__init__(**kwargs)
        self._all_cameras = list(cameras)

    def on_mount(self) -> None:
        self._rebuild()

    def watch_filter_text(self, value: str) -> None:
        self._rebuild()

    def _rebuild(self) -> None:
        self.clear()
        query = self.filter_text.lower()
        for cam in self._all_cameras:
            if query and query not in cam.common_name.lower():
                continue
            self.append(CameraListItem(cam))

    def update_cameras(self, cameras: list[Camera]) -> None:
        self._all_cameras = list(cameras)
        self._rebuild()

    def selected_camera(self) -> Camera | None:
        item = self.highlighted_child
        if isinstance(item, CameraListItem):
            return item.camera
        return None

    def count_total(self) -> int:
        return len(self._all_cameras)

    def count_unavailable(self) -> int:
        return sum(1 for c in self._all_cameras if not c.available)
