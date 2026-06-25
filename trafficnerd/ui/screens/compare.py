"""CompareScreen: two cameras side-by-side with independent refresh."""
from __future__ import annotations

from typing import Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import Header, Footer, Label
from textual.containers import Horizontal, Vertical
from textual import work

from ..widgets.image_panel import ImagePanel
from ..widgets.camera_list import CameraList, CameraListItem
from ...api.models import Camera

REFRESH_INTERVAL = 30.0


class ComparePane(ImagePanel):
    DEFAULT_CSS = """
    ComparePane {
        width: 1fr;
        height: 1fr;
        border: solid $primary-darken-2;
    }
    ComparePane.-active {
        border: solid $accent;
    }
    """

    def __init__(self, camera: Optional[Camera], **kwargs: object) -> None:
        super().__init__(**kwargs)
        self.camera = camera

    def on_mount(self) -> None:
        if self.camera:
            self._fetch()
            self.set_interval(REFRESH_INTERVAL, self._fetch)

    @work(thread=False)
    async def _fetch(self) -> None:
        if not self.camera:
            return
        client = getattr(self.app, "_client", None)
        if client is None:
            return
        self.set_loading()
        data = await client.fetch_image_bytes(self.camera.image_url)
        self.update_image(data)


class CompareScreen(Screen):
    BINDINGS = [
        Binding("q", "go_back", "Back", show=True),
        Binding("escape", "go_back", "Back", show=False),
        Binding("tab", "toggle_focus", "Switch Pane", show=True),
        Binding("r", "refresh_both", "Refresh", show=True),
    ]

    def __init__(self, left_camera: Camera, all_cameras: list[Camera], **kwargs: object) -> None:
        super().__init__(**kwargs)
        self._left = left_camera
        self._right: Optional[Camera] = None
        self._all_cameras = all_cameras
        self._focus_right = False

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal():
            with Vertical():
                yield Label(f"[bold]{self._left.common_name}[/bold]", id="left-label")
                yield ComparePane(self._left, id="left-pane")
            with Vertical():
                yield Label("[dim]Select a camera →[/dim]", id="right-label")
                yield ComparePane(None, id="right-pane")
                yield CameraList(self._all_cameras, id="right-browser")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#right-browser", CameraList).focus()

    def on_list_view_selected(self, event: CameraList.Selected) -> None:
        if isinstance(event.item, CameraListItem):
            cam = event.item.camera
            self._right = cam
            pane = self.query_one("#right-pane", ComparePane)
            pane.camera = cam
            self.query_one("#right-label", Label).update(f"[bold]{cam.common_name}[/bold]")
            self.query_one("#right-browser", CameraList).display = False
            pane._fetch()

    def action_go_back(self) -> None:
        self.dismiss()

    def action_toggle_focus(self) -> None:
        self._focus_right = not self._focus_right
        lp = self.query_one("#left-pane", ComparePane)
        rp = self.query_one("#right-pane", ComparePane)
        lp.remove_class("-active")
        rp.remove_class("-active")
        if self._focus_right:
            rp.add_class("-active")
            rp.focus()
        else:
            lp.add_class("-active")
            lp.focus()

    def action_refresh_both(self) -> None:
        self.query_one("#left-pane", ComparePane)._fetch()
        rp = self.query_one("#right-pane", ComparePane)
        if rp.camera:
            rp._fetch()
