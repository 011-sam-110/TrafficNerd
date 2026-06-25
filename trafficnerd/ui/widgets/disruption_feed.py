"""Live disruption feed widget."""
from __future__ import annotations

from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import Label, ListView, ListItem
from rich.text import Text

from ...api.models import Disruption

SEVERITY_COLORS = {
    "Serious": "red",
    "Moderate": "yellow",
    "Minor": "cyan",
    "": "white",
}


class DisruptionItem(ListItem):
    def __init__(self, d: Disruption) -> None:
        super().__init__()
        self.disruption = d

    def render(self) -> Text:
        color = SEVERITY_COLORS.get(self.disruption.severity, "white")
        t = Text()
        t.append(f"[{self.disruption.severity or '?':8}] ", style=color)
        t.append(self.disruption.category, style="bold")
        t.append(f"\n  {self.disruption.description[:60]}", style="dim")
        return t


class DisruptionFeed(Widget):
    DEFAULT_CSS = """
    DisruptionFeed {
        border: solid $primary-darken-3;
        height: 1fr;
    }
    DisruptionFeed ListView {
        height: 1fr;
    }
    """

    def __init__(self, disruptions: list[Disruption] | None = None, **kwargs: object) -> None:
        super().__init__(**kwargs)
        self._disruptions = disruptions or []

    def compose(self) -> ComposeResult:
        yield Label("[b]Live Disruptions[/b]", id="disruption-header")
        yield ListView(id="disruption-list")

    def on_mount(self) -> None:
        self._rebuild()

    def _rebuild(self) -> None:
        lv = self.query_one("#disruption-list", ListView)
        lv.clear()
        if not self._disruptions:
            lv.append(ListItem(Label("[dim]No active disruptions[/dim]")))
            return
        for d in self._disruptions[:30]:
            lv.append(DisruptionItem(d))

    def update_disruptions(self, disruptions: list[Disruption]) -> None:
        self._disruptions = disruptions
        if self.is_mounted:
            self._rebuild()
