"""Nearby cameras sidebar: haversine-sorted with bearing labels."""
from __future__ import annotations

from textual.app import ComposeResult
from textual.widgets import Label, ListView, ListItem
from textual.widget import Widget
from rich.text import Text

from ...api.models import Camera
from ...geo.haversine import haversine, bearing_label


class NearbyItem(ListItem):
    def __init__(self, camera: Camera, dist_m: float, label: str) -> None:
        super().__init__()
        self.camera = camera
        self.dist_m = dist_m
        self.dist_label = label

    def render(self) -> Text:
        t = Text()
        t.append(f"{self.dist_label:<14} ", style="dim cyan")
        t.append(self.camera.common_name, style="white" if self.camera.available else "dim")
        return t


class NearbyPanel(Widget):
    DEFAULT_CSS = """
    NearbyPanel {
        width: 30;
        border: solid $primary-darken-3;
    }
    NearbyPanel ListView {
        height: 1fr;
    }
    """

    def __init__(self, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self._items: list[NearbyItem] = []

    def compose(self) -> ComposeResult:
        yield Label("[b]Nearby[/b]", id="nearby-header")
        yield ListView(id="nearby-list")

    def update(self, origin: Camera, all_cameras: list[Camera], limit: int = 12) -> None:
        nearby = []
        for cam in all_cameras:
            if cam.id == origin.id:
                continue
            d = haversine(origin.lat, origin.lon, cam.lat, cam.lon)
            lbl = bearing_label(origin.lat, origin.lon, cam.lat, cam.lon)
            nearby.append((d, lbl, cam))
        nearby.sort(key=lambda x: x[0])
        nearby = nearby[:limit]

        lv = self.query_one("#nearby-list", ListView)
        lv.clear()
        self._items = []
        for d, lbl, cam in nearby:
            item = NearbyItem(cam, d, lbl)
            self._items.append(item)
            lv.append(item)

    def selected_camera(self) -> Camera | None:
        lv = self.query_one("#nearby-list", ListView)
        item = lv.highlighted_child
        if isinstance(item, NearbyItem):
            return item.camera
        return None
