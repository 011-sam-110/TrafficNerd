"""Per-camera watch mode: background polling + change detection."""
from __future__ import annotations

from typing import Callable, Optional


AlertCallback = Callable[[str, str, float], None]  # (camera_id, name, score)

ALERT_THRESHOLD = 0.08  # congestion score that triggers an alert


class WatchState:
    def __init__(self) -> None:
        self._watched: dict[str, str] = {}  # camera_id -> camera_name
        self._alerted: dict[str, float] = {}  # camera_id -> last alerted score
        self._callbacks: list[AlertCallback] = []

    def watch(self, camera_id: str, camera_name: str) -> None:
        self._watched[camera_id] = camera_name

    def unwatch(self, camera_id: str) -> None:
        self._watched.pop(camera_id, None)
        self._alerted.pop(camera_id, None)

    def is_watched(self, camera_id: str) -> bool:
        return camera_id in self._watched

    def toggle(self, camera_id: str, camera_name: str) -> bool:
        if self.is_watched(camera_id):
            self.unwatch(camera_id)
            return False
        else:
            self.watch(camera_id, camera_name)
            return True

    def watched_ids(self) -> list[str]:
        return list(self._watched.keys())

    def register_callback(self, fn: AlertCallback) -> None:
        self._callbacks.append(fn)

    def check_alert(self, camera_id: str, score: float) -> bool:
        """Return True if alert should fire (score crosses threshold from below)."""
        if camera_id not in self._watched:
            return False
        prev = self._alerted.get(camera_id, 0.0)
        if score >= ALERT_THRESHOLD and prev < ALERT_THRESHOLD:
            self._alerted[camera_id] = score
            name = self._watched[camera_id]
            for cb in self._callbacks:
                try:
                    cb(camera_id, name, score)
                except Exception:
                    pass
            return True
        if score < ALERT_THRESHOLD * 0.8:  # hysteresis
            self._alerted[camera_id] = score
        return False
