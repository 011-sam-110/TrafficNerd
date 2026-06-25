"""Camera image display widget using Unicode half-block art."""
from __future__ import annotations

from typing import Optional

from textual.widget import Widget
from textual.app import RenderResult
from rich.text import Text

from ...image.renderer import image_to_rich, placeholder_art, INLINE_PROTOCOL


class ImagePanel(Widget):
    can_focus = False  # must not steal key events from screen

    DEFAULT_CSS = """
    ImagePanel {
        border: solid $primary-darken-3;
    }
    """

    def __init__(self, palette_id: str = "greyscale", **kwargs: object) -> None:
        super().__init__(**kwargs)
        self._image_bytes: Optional[bytes] = None
        self._palette_id = palette_id
        self._loading = True

    def render(self) -> RenderResult:
        w, h = self.size.width, self.size.height
        if w <= 0 or h <= 0:
            return Text()
        if self._loading or self._image_bytes is None:
            return placeholder_art(w, h)
        return image_to_rich(self._image_bytes, w, h, self._palette_id)

    def update_image(self, image_bytes: Optional[bytes]) -> None:
        self._loading = False
        self._image_bytes = image_bytes
        self.refresh()

    def set_loading(self) -> None:
        self._loading = True
        self.refresh()

    def set_palette(self, palette_id: str) -> None:
        self._palette_id = palette_id
        self.refresh()
