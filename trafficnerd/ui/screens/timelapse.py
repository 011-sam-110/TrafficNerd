"""TimelapseScreen: VCR-style playback of recorded frames."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from textual.app import ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import Header, Footer, Label
from textual.containers import Vertical

from ..widgets.image_panel import ImagePanel
from ..widgets.vcr_controls import VCRControls
from ...api.models import Camera
from ...image import recorder


class TimelapseScreen(Screen):
    BINDINGS = [
        Binding("q", "go_back", "Back", show=True),
        Binding("escape", "go_back", "Back", show=False),
        Binding("space", "toggle_play", "Play/Pause", show=True),
        Binding("l", "step_forward", "→ Frame", show=True),
        Binding("j", "step_back", "← Frame", show=True),
        Binding("period", "speed_up", "Speed+", show=True),
        Binding("comma", "speed_down", "Speed-", show=True),
        Binding("left_square_bracket", "go_start", "⏮", show=False),
        Binding("right_square_bracket", "go_end", "⏭", show=False),
        Binding("e", "export_gif", "Export GIF", show=True),
    ]

    def __init__(self, camera: Camera, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self.camera = camera
        self._frames: list[Path] = []
        self._play_timer = None

    def compose(self) -> ComposeResult:
        yield Header()
        yield Label(f"[bold]{self.camera.common_name}[/bold] — Time-lapse Playback", id="tl-title")
        yield ImagePanel(id="tl-image")
        yield VCRControls(id="vcr")
        yield Footer()

    def on_mount(self) -> None:
        self._frames = recorder.list_frames(self.camera.id)
        vcr = self.query_one("#vcr", VCRControls)
        if self._frames:
            start = self._frame_ts_str(self._frames[0])
            end = self._frame_ts_str(self._frames[-1])
            vcr.set_range(start, end, len(self._frames))
            self._show_frame(0)
        else:
            self.query_one("#tl-title", Label).update(
                f"[bold]{self.camera.common_name}[/bold] — [red]No recorded frames[/red]"
            )

    def _frame_ts_str(self, path: Path) -> str:
        ts = recorder.frame_timestamp(path)
        return ts.strftime("%H:%M") if ts else path.stem

    def _show_frame(self, idx: int) -> None:
        if not self._frames:
            return
        idx = max(0, min(len(self._frames) - 1, idx))
        data = recorder.load_frame(self._frames[idx])
        self.query_one("#tl-image", ImagePanel).update_image(data)
        self.query_one("#vcr", VCRControls).frame_index = idx

    def action_go_back(self) -> None:
        self.dismiss()

    def action_toggle_play(self) -> None:
        vcr = self.query_one("#vcr", VCRControls)
        vcr.playing = not vcr.playing
        if vcr.playing:
            self._play_timer = self.set_interval(1 / vcr.speed, self._advance)
        else:
            if self._play_timer:
                self._play_timer.stop()
                self._play_timer = None

    def _advance(self) -> None:
        vcr = self.query_one("#vcr", VCRControls)
        if vcr.frame_index >= len(self._frames) - 1:
            vcr.playing = False
            if self._play_timer:
                self._play_timer.stop()
                self._play_timer = None
            return
        idx = vcr.step_forward()
        self._show_frame(idx)

    def action_step_forward(self) -> None:
        vcr = self.query_one("#vcr", VCRControls)
        idx = vcr.step_forward()
        self._show_frame(idx)

    def action_step_back(self) -> None:
        vcr = self.query_one("#vcr", VCRControls)
        idx = vcr.step_back()
        self._show_frame(idx)

    def action_speed_up(self) -> None:
        self.query_one("#vcr", VCRControls).speed_up()
        self._restart_timer_if_playing()

    def action_speed_down(self) -> None:
        self.query_one("#vcr", VCRControls).speed_down()
        self._restart_timer_if_playing()

    def _restart_timer_if_playing(self) -> None:
        vcr = self.query_one("#vcr", VCRControls)
        if vcr.playing and self._play_timer:
            self._play_timer.stop()
            self._play_timer = self.set_interval(1 / vcr.speed, self._advance)

    def action_go_start(self) -> None:
        self.query_one("#vcr", VCRControls).go_start()
        self._show_frame(0)

    def action_go_end(self) -> None:
        vcr = self.query_one("#vcr", VCRControls)
        vcr.go_end()
        self._show_frame(vcr.frame_index)

    def action_export_gif(self) -> None:
        from pathlib import Path as P
        from datetime import datetime
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        name = self.camera.common_name.replace(" ", "_").replace("/", "-")
        out = P.home() / "Desktop" / f"{name}_{ts}.gif"
        self.notify("Exporting GIF… this may take a moment")
        ok = recorder.export_gif(self.camera.id, out)
        if ok:
            self.notify(f"GIF saved: {out.name}")
        else:
            self.notify("GIF export failed (Pillow required, or no frames)", severity="error")
