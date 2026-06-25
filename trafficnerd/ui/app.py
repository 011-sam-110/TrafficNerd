"""TrafficNerdApp: root Textual app with startup sequence and global state."""
from __future__ import annotations

from typing import Optional

from textual.app import App, ComposeResult
from textual import work

from ..api.client import TfLClient
from ..api.models import Camera, Disruption, TubeLineStatus
from ..geo.haversine import haversine
from ..state.congestion import CongestionState
from ..state.favourites import FavouritesState
from ..state.watch import WatchState
from .screens.browser import BrowserScreen
from .widgets.radar_sweep import RadarSweep


class TrafficNerdApp(App):
    CSS = """
    Screen {
        background: #0d0d0d;
        color: #e0e0e0;
    }
    Header {
        background: #1a1a2e;
        color: #00ff88;
    }
    Footer {
        background: #1a1a2e;
        color: #888888;
    }
    """

    def __init__(
        self,
        initial_camera: Optional[str] = None,
        near: Optional[tuple[float, float]] = None,
        grid_cameras: Optional[list[str]] = None,
        situation_mode: bool = False,
        watch_group: Optional[str] = None,
        notify_watch: bool = False,
        **kwargs: object,
    ) -> None:
        super().__init__(**kwargs)
        self._initial_camera = initial_camera
        self._near = near
        self._grid_cameras = grid_cameras or []
        self._situation_mode = situation_mode
        self._watch_group = watch_group
        self._notify_watch = notify_watch

        self._client = TfLClient()
        self.congestion = CongestionState()
        self.favourites = FavouritesState()
        self.watch_state = WatchState()

        self._cameras: list[Camera] = []
        self._disruptions: list[Disruption] = []
        self._tube_statuses: list[TubeLineStatus] = []
        self._loading = True
        self._launched = False  # guard against double-launch

    def compose(self) -> ComposeResult:
        yield RadarSweep(on_complete=self._on_radar_done, id="radar")

    async def on_mount(self) -> None:
        await self._client.__aenter__()
        self._startup()  # @work decorator starts the worker

    @work(exclusive=True)
    async def _startup(self) -> None:
        try:
            cameras, disruptions, tube = await self._client.fetch_all()
            self._cameras = cameras
            self._disruptions = disruptions
            self._tube_statuses = tube

            for cam in self._cameras:
                for d in self._disruptions:
                    if d.lat is not None and d.lon is not None:
                        if haversine(cam.lat, cam.lon, d.lat, d.lon) <= 200:
                            cam.disruption_nearby = True
                            break
        except Exception as exc:
            self.log(f"Startup error: {exc}")

        self._loading = False
        self._try_launch()

    def _on_radar_done(self) -> None:
        """Called by RadarSweep when the animation finishes."""
        self._try_launch()

    def _try_launch(self) -> None:
        """Launch main UI only once both loading and animation are done."""
        if self._launched or self._loading:
            return
        self._launched = True
        try:
            self.query_one("#radar", RadarSweep).remove()
        except Exception:
            pass
        self._launch_main()

    def _launch_main(self) -> None:
        cameras = self._cameras
        offline = self._client.offline

        if self._situation_mode:
            from .screens.situation import SituationRoomScreen
            self.push_screen(
                SituationRoomScreen(
                    cameras, self._disruptions, self._tube_statuses,
                    self.congestion, self.favourites,
                )
            )
            return

        if self._grid_cameras:
            selected = [
                c for c in cameras
                if c.common_name in self._grid_cameras or c.id in self._grid_cameras
            ]
            if selected:
                from .screens.grid import GridScreen
                self.push_screen(GridScreen(selected))
                return

        browser = BrowserScreen(cameras, offline=offline)
        self.push_screen(browser)

        if self._initial_camera:
            cam = next(
                (c for c in cameras if c.common_name.lower() == self._initial_camera.lower()),
                None,
            )
            if cam:
                from .screens.viewer import ViewerScreen
                self.push_screen(
                    ViewerScreen(cam, cameras, self._tube_statuses, self._disruptions,
                                 self.congestion, self.watch_state, self.favourites)
                )
            return

        if self._near:
            lat, lon = self._near
            closest = min(cameras, key=lambda c: haversine(lat, lon, c.lat, c.lon), default=None)
            if closest:
                from .screens.viewer import ViewerScreen
                self.push_screen(
                    ViewerScreen(closest, cameras, self._tube_statuses, self._disruptions,
                                 self.congestion, self.watch_state, self.favourites)
                )
            return

        if self._watch_group:
            ids = self.favourites.get_group(self._watch_group)
            for cid in ids:
                cam = next((c for c in cameras if c.id == cid), None)
                if cam:
                    self.watch_state.watch(cid, cam.common_name)
            if self._notify_watch:
                from ..notify import dispatcher
                self.watch_state.register_callback(
                    lambda cid, name, score: dispatcher.send(
                        "TrafficNerd Watch", f"{name}: scene change ({score:.2f})"
                    )
                )

    async def on_unmount(self) -> None:
        await self._client.__aexit__(None, None, None)
