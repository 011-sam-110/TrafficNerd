"""Per-camera congestion score ring buffer and sparkline rendering."""
from __future__ import annotations

from collections import deque
from datetime import datetime
from typing import Optional

RING_SIZE = 10
SPARKLINE_CHARS = "▁▂▃▄▅▆▇█"
CONGESTION_LABELS = [(0.02, "QUIET"), (0.06, "MOVING"), (0.12, "BUSY"), (1.0, "HEAVY")]


class CongestionState:
    def __init__(self, ring_size: int = RING_SIZE) -> None:
        self._scores: dict[str, deque[float]] = {}
        self._last_changed: dict[str, Optional[datetime]] = {}
        self._ring_size = ring_size

    def record(self, camera_id: str, score: float) -> None:
        if camera_id not in self._scores:
            self._scores[camera_id] = deque(maxlen=self._ring_size)
            self._last_changed[camera_id] = None
        buf = self._scores[camera_id]
        prev = buf[-1] if buf else 0.0
        buf.append(score)
        # Track last meaningful change (>noise threshold)
        if abs(score - prev) > 0.005:
            self._last_changed[camera_id] = datetime.now()

    def latest(self, camera_id: str) -> float:
        buf = self._scores.get(camera_id)
        return buf[-1] if buf else 0.0

    def history(self, camera_id: str) -> list[float]:
        return list(self._scores.get(camera_id, []))

    def sparkline(self, camera_id: str) -> str:
        scores = self.history(camera_id)
        if not scores:
            return SPARKLINE_CHARS[0] * 5
        max_s = max(scores) or 1.0
        return "".join(
            SPARKLINE_CHARS[min(len(SPARKLINE_CHARS) - 1, int(s / max_s * (len(SPARKLINE_CHARS) - 1)))]
            for s in scores
        )

    def label(self, camera_id: str) -> str:
        score = self.latest(camera_id)
        for threshold, label in CONGESTION_LABELS:
            if score <= threshold:
                return label
        return "HEAVY"

    def bar(self, camera_id: str, width: int = 5) -> str:
        score = self.latest(camera_id)
        filled = int(score * width * 5)  # rough scaling
        full = min(width, filled)
        return "▓" * full + "░" * (width - full)

    def last_changed_str(self, camera_id: str) -> str:
        ts = self._last_changed.get(camera_id)
        if ts is None:
            return "never"
        delta = int((datetime.now() - ts).total_seconds())
        if delta < 60:
            return f"{delta}s ago"
        if delta < 3600:
            return f"{delta // 60}m ago"
        return f"{delta // 3600}h ago"

    def heatmap_color(self, camera_id: str) -> str:
        """Return an ANSI-compatible color string from blue→yellow→red."""
        score = self.latest(camera_id)
        if score < 0.03:
            return "#4488FF"
        if score < 0.07:
            return "#44FFAA"
        if score < 0.12:
            return "#FFDD00"
        return "#FF3300"

    def all_scores(self) -> dict[str, float]:
        return {cid: self.latest(cid) for cid in self._scores}
