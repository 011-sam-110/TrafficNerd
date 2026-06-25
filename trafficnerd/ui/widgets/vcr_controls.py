"""VCR-style playback control strip for TimelapseScreen."""
from __future__ import annotations

from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import Label
from textual.reactive import reactive
from rich.text import Text

SPEED_STEPS = [0.25, 0.5, 1.0, 2.0, 4.0, 8.0]


class VCRControls(Widget):
    DEFAULT_CSS = """
    VCRControls {
        height: 3;
        border: solid $primary-darken-3;
        padding: 0 1;
    }
    """

    frame_index: reactive[int] = reactive(0)
    total_frames: reactive[int] = reactive(0)
    playing: reactive[bool] = reactive(False)
    speed_index: reactive[int] = reactive(2)  # index into SPEED_STEPS

    def __init__(self, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self._start_ts: str = ""
        self._end_ts: str = ""

    def compose(self) -> ComposeResult:
        yield Label("", id="vcr-bar")

    def watch_frame_index(self, _: int) -> None:
        self._update()

    def watch_playing(self, _: bool) -> None:
        self._update()

    def watch_speed_index(self, _: int) -> None:
        self._update()

    def set_range(self, start_ts: str, end_ts: str, total: int) -> None:
        self._start_ts = start_ts
        self._end_ts = end_ts
        self.total_frames = total
        self._update()

    def _update(self) -> None:
        if not self.is_mounted:
            return
        t = self.total_frames
        i = self.frame_index
        pct = (i / max(1, t - 1)) * 10
        bar_filled = int(pct)
        bar = "█" * bar_filled + "░" * (10 - bar_filled)
        play_icon = "▶" if self.playing else "⏸"
        speed = SPEED_STEPS[self.speed_index]
        speed_str = f"×{speed}"
        label = self.query_one("#vcr-bar", Label)
        label.update(
            f"⏮ ⏪ {play_icon} ⏩ ⏭  [{bar}]  "
            f"{self._start_ts}→{self._end_ts}  "
            f"{i+1}/{t}  {speed_str}"
        )

    @property
    def speed(self) -> float:
        return SPEED_STEPS[self.speed_index]

    def speed_up(self) -> None:
        self.speed_index = min(len(SPEED_STEPS) - 1, self.speed_index + 1)

    def speed_down(self) -> None:
        self.speed_index = max(0, self.speed_index - 1)

    def step_forward(self) -> int:
        self.frame_index = min(max(0, self.total_frames - 1), self.frame_index + 1)
        return self.frame_index

    def step_back(self) -> int:
        self.frame_index = max(0, self.frame_index - 1)
        return self.frame_index

    def go_start(self) -> None:
        self.frame_index = 0

    def go_end(self) -> None:
        self.frame_index = max(0, self.total_frames - 1)
