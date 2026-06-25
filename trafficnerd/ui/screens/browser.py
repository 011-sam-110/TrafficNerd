"""BrowserScreen: filterable camera list with disruption flags."""
from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import Header, Footer, Input, Label

from ..widgets.camera_list import CameraList, CameraListItem
from ...api.models import Camera

BOROUGH_CAMERAS: dict[str, str] = {
    "1": "City of London",
    "2": "Westminster",
    "3": "Southwark",
    "4": "Tower Hamlets",
    "5": "Hackney",
    "6": "Lambeth",
    "7": "Wandsworth",
    "8": "Islington",
    "9": "Camden",
}


class BrowserScreen(Screen):
    BINDINGS = [
        Binding("slash", "focus_search", "Search", show=True),
        Binding("/", "focus_search", "Search", show=False),
        Binding("escape", "clear_search", "Clear", show=False),
        Binding("enter", "select_camera", "View", show=True),
        Binding("m", "push_map", "Map", show=True),
        Binding("S", "push_situation", "Situation", show=True),
        Binding("g", "push_grid", "Grid", show=True),
        Binding("n", "push_graph", "Network", show=True),
        Binding("f", "push_favourites", "Favourites", show=True),
        Binding("1", "borough_1", show=False),
        Binding("2", "borough_2", show=False),
        Binding("3", "borough_3", show=False),
        Binding("4", "borough_4", show=False),
        Binding("5", "borough_5", show=False),
        Binding("6", "borough_6", show=False),
        Binding("7", "borough_7", show=False),
        Binding("8", "borough_8", show=False),
        Binding("9", "borough_9", show=False),
        Binding("q", "app.quit", "Quit", show=True),
    ]

    def __init__(self, cameras: list[Camera], offline: bool = False, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self._cameras = cameras
        self._offline = offline

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        if self._offline:
            yield Label("[bold red]⚠ Offline — cached data[/bold red]", id="offline-banner")
        total = len(self._cameras)
        unavail = sum(1 for c in self._cameras if not c.available)
        yield Label(
            f"[bold]{total}[/bold] cameras / [red]{unavail}[/red] unavailable  "
            f"[dim]j/k=navigate  enter=view  /=search  m=map  g=grid  q=quit[/dim]",
            id="count-badge",
        )
        yield Input(placeholder="Search cameras…", id="search-input")
        yield CameraList(self._cameras, id="camera-list")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#search-input", Input).display = False
        self.query_one("#camera-list", CameraList).focus()

    def action_focus_search(self) -> None:
        inp = self.query_one("#search-input", Input)
        inp.display = True
        inp.focus()

    def action_clear_search(self) -> None:
        inp = self.query_one("#search-input", Input)
        inp.value = ""
        inp.display = False
        self.query_one("#camera-list", CameraList).filter_text = ""
        self.query_one("#camera-list", CameraList).focus()

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "search-input":
            self.query_one("#camera-list", CameraList).filter_text = event.value

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "search-input":
            event.input.display = False
            self.query_one("#camera-list", CameraList).focus()

    def action_select_camera(self) -> None:
        cam = self.query_one("#camera-list", CameraList).selected_camera()
        if cam:
            self._open_viewer(cam)

    def on_list_view_selected(self, event: CameraList.Selected) -> None:
        if isinstance(event.item, CameraListItem):
            self._open_viewer(event.item.camera)

    def _open_viewer(self, cam: Camera) -> None:
        from .viewer import ViewerScreen
        self.app.push_screen(
            ViewerScreen(
                cam,
                self._cameras,
                getattr(self.app, "_tube_statuses", []),
                getattr(self.app, "_disruptions", []),
                getattr(self.app, "congestion", None),
                getattr(self.app, "watch_state", None),
                getattr(self.app, "favourites", None),
            )
        )

    def action_push_map(self) -> None:
        from .map import MapScreen
        self.app.push_screen(MapScreen(self._cameras, getattr(self.app, "congestion", None)))

    def action_push_situation(self) -> None:
        from .situation import SituationRoomScreen
        self.app.push_screen(
            SituationRoomScreen(
                self._cameras,
                getattr(self.app, "_disruptions", []),
                getattr(self.app, "_tube_statuses", []),
                getattr(self.app, "congestion", None),
                getattr(self.app, "favourites", None),
            )
        )

    def action_push_grid(self) -> None:
        from .grid import GridScreen
        self.app.push_screen(GridScreen(self._cameras[:4]))

    def action_push_graph(self) -> None:
        from .graph import GraphScreen
        self.app.push_screen(GraphScreen(self._cameras, getattr(self.app, "congestion", None)))

    def action_push_favourites(self) -> None:
        self.app.notify("Open a camera viewer and press f to add it to favourites")

    def _borough_jump(self, key: str) -> None:
        search = BOROUGH_CAMERAS.get(key, "")
        if search:
            cl = self.query_one("#camera-list", CameraList)
            cl.filter_text = search
            inp = self.query_one("#search-input", Input)
            inp.value = search
            inp.display = True

    def action_borough_1(self) -> None: self._borough_jump("1")
    def action_borough_2(self) -> None: self._borough_jump("2")
    def action_borough_3(self) -> None: self._borough_jump("3")
    def action_borough_4(self) -> None: self._borough_jump("4")
    def action_borough_5(self) -> None: self._borough_jump("5")
    def action_borough_6(self) -> None: self._borough_jump("6")
    def action_borough_7(self) -> None: self._borough_jump("7")
    def action_borough_8(self) -> None: self._borough_jump("8")
    def action_borough_9(self) -> None: self._borough_jump("9")

    def update_cameras(self, cameras: list[Camera], offline: bool = False) -> None:
        self._cameras = cameras
        self._offline = offline
        self.query_one("#camera-list", CameraList).update_cameras(cameras)
        total = len(cameras)
        unavail = sum(1 for c in cameras if not c.available)
        self.query_one("#count-badge", Label).update(
            f"[bold]{total}[/bold] cameras / [red]{unavail}[/red] unavailable"
        )
