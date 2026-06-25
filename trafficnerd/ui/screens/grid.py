"""GridScreen: 2×2 or 3×3 independently-refreshing camera grid."""
from __future__ import annotations

from typing import Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import Header, Footer, Label
from textual.containers import Grid
from textual import work

from ..widgets.image_panel import ImagePanel
from ...api.models import Camera

REFRESH_INTERVAL = 30.0


class CameraCell(ImagePanel):
    DEFAULT_CSS = """
    CameraCell {
        border: solid $primary-darken-2;
        height: 1fr;
        width: 1fr;
    }
    CameraCell.-focused {
        border: solid $accent;
    }
    """

    def __init__(self, camera: Optional[Camera], **kwargs: object) -> None:
        super().__init__(**kwargs)
        self.camera = camera
        self._timer = None

    def on_mount(self) -> None:
        if self.camera:
            self._do_fetch()
            self._timer = self.set_interval(REFRESH_INTERVAL, self._do_fetch)

    def _do_fetch(self) -> None:
        if self.camera:
            self._fetch()

    @work(thread=False)
    async def _fetch(self) -> None:
        client = getattr(self.app, "_client", None)
        if client is None or not self.camera:
            return
        self.set_loading()
        data = await client.fetch_image_bytes(self.camera.image_url)
        self.update_image(data)


class GridScreen(Screen):
    BINDINGS = [
        Binding("q", "go_back", "Back", show=True),
        Binding("escape", "go_back", "Back", show=False),
        Binding("tab", "focus_next", "Next", show=True),
        Binding("shift+tab", "focus_prev", "Prev", show=True),
        Binding("enter", "open_viewer", "View", show=True),
        Binding("r", "refresh_all", "Refresh All", show=True),
    ]

    def __init__(self, cameras: list[Camera], cols: int = 2, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self._cameras = cameras[:9]
        self._cols = cols if len(cameras) <= 4 else 3

    def compose(self) -> ComposeResult:
        yield Header()
        n = len(self._cameras)
        size = self._cols
        grid_str = f"{size}x{size}"
        with Grid(id="camera-grid"):
            for i in range(size * size):
                cam = self._cameras[i] if i < n else None
                name = cam.common_name if cam else "—"
                yield CameraCell(cam, id=f"cell-{i}")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("CameraCell").focus()

    def action_go_back(self) -> None:
        self.dismiss()

    def action_open_viewer(self) -> None:
        focused = self.focused
        if isinstance(focused, CameraCell) and focused.camera:
            from .viewer import ViewerScreen
            self.app.push_screen(ViewerScreen(focused.camera, self._cameras))

    def action_refresh_all(self) -> None:
        for cell in self.query(CameraCell):
            cell._fetch()
