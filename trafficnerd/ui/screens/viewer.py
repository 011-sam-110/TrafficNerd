"""ViewerScreen: camera image + metadata + nearby + tube + congestion."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import Header, Footer, Label
from textual.containers import Horizontal, Vertical
from textual import work

from ..widgets.image_panel import ImagePanel
from ..widgets.congestion_bar import CongestionBar
from ..widgets.nearby_panel import NearbyPanel
from ..widgets.tube_strip import TubeStrip
from ..widgets.disruption_feed import DisruptionFeed
from ...api.models import Camera, TubeLineStatus, Disruption
from ...image import diff as img_diff
from ...image import recorder
from ...state.congestion import CongestionState
from ...state.watch import WatchState
from ...state.favourites import FavouritesState
from ...notify import dispatcher

REFRESH_INTERVAL = 30.0


class ViewerScreen(Screen):
    BINDINGS = [
        Binding("q", "go_back", "Back", show=True),
        Binding("escape", "go_back", "Back", show=False),
        Binding("r", "refresh_image", "Refresh", show=True),
        Binding("s", "screenshot", "Save", show=True),
        Binding("t", "toggle_record", "Record", show=True),
        Binding("T", "playback", "Playback", show=True),
        Binding("w", "toggle_watch", "Watch", show=True),
        Binding("c", "compare", "Compare", show=True),
        Binding("C", "cycle_palette", "Palette", show=True),
        Binding("G", "ghost_mode", "Ghost", show=True),
        Binding("D", "director_mode", "Director", show=True),
        Binding("f", "add_favourite", "Favourite", show=True),
        Binding("j", "nearby_down", "↓ Nearby", show=False),
        Binding("k", "nearby_up", "↑ Nearby", show=False),
        Binding("enter", "nearby_select", "Jump", show=False),
    ]

    def __init__(
        self,
        camera: Camera,
        all_cameras: list[Camera],
        tube_statuses: Optional[list[TubeLineStatus]] = None,
        disruptions: Optional[list[Disruption]] = None,
        congestion: Optional[CongestionState] = None,
        watch_state: Optional[WatchState] = None,
        favourites: Optional[FavouritesState] = None,
        **kwargs: object,
    ) -> None:
        super().__init__(**kwargs)
        self.camera = camera
        self._all_cameras = all_cameras
        self._tube_statuses = tube_statuses or []
        self._disruptions = disruptions or []
        self._congestion = congestion or CongestionState()
        self._watch = watch_state or WatchState()
        self._favourites = favourites or FavouritesState()
        self._prev_bytes: Optional[bytes] = None
        self._current_bytes: Optional[bytes] = None
        self._palette_id = "greyscale"
        self._recording = False

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal():
            with Vertical(id="main-panel"):
                yield ImagePanel(id="image-panel")
                yield Label("", id="meta-label")
                yield CongestionBar(self._congestion, self.camera.id, id="congestion-bar")
            with Vertical(id="side-panel"):
                yield NearbyPanel(id="nearby-panel")
                yield TubeStrip(self._tube_statuses, id="tube-strip")
                yield DisruptionFeed(self._nearby_disruptions(), id="disruption-feed")
        yield Footer()

    def on_mount(self) -> None:
        self._fetch_image()
        self.query_one("#nearby-panel", NearbyPanel).update(self.camera, self._all_cameras)
        self.set_interval(REFRESH_INTERVAL, self._fetch_image)
        self._update_meta()

    def action_go_back(self) -> None:
        self.dismiss()

    def _nearby_disruptions(self) -> list[Disruption]:
        from ...geo.haversine import haversine
        result = []
        for d in self._disruptions:
            if d.lat is not None and d.lon is not None:
                if haversine(self.camera.lat, self.camera.lon, d.lat, d.lon) <= 200:
                    result.append(d)
        return result[:10]

    def _update_meta(self) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        watch_flag = " [bold yellow]👁 WATCHING[/bold yellow]" if self._watch.is_watched(self.camera.id) else ""
        rec_flag = " [bold red]● REC[/bold red]" if self._recording else ""
        avail = "[green]Available[/green]" if self.camera.available else "[red]Unavailable[/red]"
        fav = " [yellow]★[/yellow]" if self._favourites.is_favourite(self.camera.id) else ""
        self.query_one("#meta-label", Label).update(
            f"[bold]{self.camera.common_name}[/bold]{fav}\n"
            f"ID: {self.camera.id}  Lat: {self.camera.lat:.4f}  Lon: {self.camera.lon:.4f}\n"
            f"Status: {avail}{watch_flag}{rec_flag}  Updated: {ts}"
        )

    @work
    async def _fetch_image(self) -> None:
        panel = self.query_one("#image-panel", ImagePanel)
        if not self.camera.available:
            panel.update_image(None)
            return
        panel.set_loading()
        client = getattr(self.app, "_client", None)
        if client is None:
            return
        data = await client.fetch_image_bytes(self.camera.image_url)
        if data:
            self._prev_bytes = self._current_bytes
            self._current_bytes = data
            if self._prev_bytes:
                score = img_diff.congestion_score(self._prev_bytes, data)
                self._congestion.record(self.camera.id, score)
                self._watch.check_alert(self.camera.id, score)
                self.query_one("#congestion-bar", CongestionBar).refresh()
            if self._recording:
                recorder.save_frame(self.camera.id, data)
            panel.update_image(data)
        else:
            panel.update_image(None)
        self._update_meta()

    def action_refresh_image(self) -> None:
        self._fetch_image()

    def action_cycle_palette(self) -> None:
        from ...image.palette import next_palette, PALETTE_LABELS
        self._palette_id = next_palette(self._palette_id)
        self.query_one("#image-panel", ImagePanel).set_palette(self._palette_id)
        self.notify(f"Palette: {PALETTE_LABELS.get(self._palette_id, self._palette_id)}")

    def action_screenshot(self) -> None:
        if not self._current_bytes:
            self.notify("No image to save", severity="warning")
            return
        from pathlib import Path
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        name = self.camera.common_name.replace(" ", "_").replace("/", "-")
        out = Path.home() / "Desktop" / f"{name}_{ts}.jpg"
        out.write_bytes(self._current_bytes)
        self.notify(f"Saved: {out.name}")

    def action_toggle_record(self) -> None:
        self._recording = not self._recording
        self.notify(f"Recording {'started' if self._recording else 'stopped'}")
        self._update_meta()

    def action_playback(self) -> None:
        from .timelapse import TimelapseScreen
        self.app.push_screen(TimelapseScreen(self.camera))

    def action_toggle_watch(self) -> None:
        active = self._watch.toggle(self.camera.id, self.camera.common_name)
        if active:
            self._watch.register_callback(
                lambda cid, name, score: dispatcher.send(
                    "TrafficNerd Alert", f"{name}: scene change (score {score:.2f})"
                )
            )
        self.notify(f"Watch mode {'ON' if active else 'OFF'}")
        self._update_meta()

    def action_compare(self) -> None:
        from .compare import CompareScreen
        self.app.push_screen(CompareScreen(self.camera, self._all_cameras))

    def action_ghost_mode(self) -> None:
        if not self._current_bytes:
            self.notify("No current image", severity="warning")
            return
        yesterday = recorder.find_ghost_frame(self.camera.id, datetime.now())
        if not yesterday:
            self.notify("No yesterday frame cached for ghost mode", severity="warning")
            return
        panel = self.query_one("#image-panel", ImagePanel)
        w, h = panel.size.width, panel.size.height
        ghost_bytes = img_diff.ghost_diff(self._current_bytes, yesterday, w, h)
        if ghost_bytes:
            panel.update_image(ghost_bytes)
            self.notify("Ghost mode: diff overlay active")
        else:
            self.notify("Ghost diff failed", severity="error")

    def action_director_mode(self) -> None:
        self.notify("Open Situation Room (S) for Director Mode")

    def action_add_favourite(self) -> None:
        groups = self._favourites.group_names()
        if not groups:
            self._favourites.create_group("Default")
            groups = ["Default"]
        self._favourites.add_camera(groups[0], self.camera.id)
        self.notify(f"Added to '{groups[0]}'")
        self._update_meta()

    def action_nearby_down(self) -> None:
        try:
            self.query_one("#nearby-panel", NearbyPanel).query_one("ListView").action_cursor_down()
        except Exception:
            pass

    def action_nearby_up(self) -> None:
        try:
            self.query_one("#nearby-panel", NearbyPanel).query_one("ListView").action_cursor_up()
        except Exception:
            pass

    def action_nearby_select(self) -> None:
        cam = self.query_one("#nearby-panel", NearbyPanel).selected_camera()
        if cam:
            self.dismiss()
            self.app.push_screen(
                ViewerScreen(
                    cam, self._all_cameras, self._tube_statuses, self._disruptions,
                    self._congestion, self._watch, self._favourites,
                )
            )
