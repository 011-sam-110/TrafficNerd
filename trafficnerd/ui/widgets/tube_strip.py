"""Tube line status strip widget."""
from __future__ import annotations

from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import Label
from rich.text import Text

from ...api.models import TubeLineStatus

STATUS_ICONS = {
    "Good Service": "●",
    "Minor Delays": "◐",
    "Severe Delays": "◑",
    "Part Suspended": "◉",
    "Suspended": "○",
    "Part Closure": "◉",
    "Closed": "○",
    "Planned Closure": "○",
    "Unknown": "?",
}


class TubeStrip(Widget):
    DEFAULT_CSS = """
    TubeStrip {
        height: auto;
        border: solid $primary-darken-3;
        padding: 0 1;
    }
    """

    def __init__(self, statuses: list[TubeLineStatus] | None = None, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self._statuses: list[TubeLineStatus] = statuses or []

    def compose(self) -> ComposeResult:
        yield Label("[b]Tube Status[/b]")
        for s in self._statuses:
            yield Label(self._render_line(s))

    def _render_line(self, s: TubeLineStatus) -> str:
        icon = STATUS_ICONS.get(s.status, "?")
        color = s.color.lstrip("#")
        return f"[#{color}]{icon}[/] {s.name} — {s.status}"

    def update_statuses(self, statuses: list[TubeLineStatus]) -> None:
        self._statuses = statuses
        self.remove_children()
        self.mount(Label("[b]Tube Status[/b]"))
        for s in statuses:
            self.mount(Label(self._render_line(s)))
