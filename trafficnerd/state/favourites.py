"""Named camera groups — CRUD and JSON persistence."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

CONFIG_DIR = Path.home() / ".config" / "trafficnerd"
FAVOURITES_FILE = CONFIG_DIR / "favourites.json"

DEFAULT_GROUPS: dict[str, list[str]] = {}


class FavouritesState:
    def __init__(self) -> None:
        self._groups: dict[str, list[str]] = {}
        self.load()

    # ── persistence ──────────────────────────────────────────────────────────

    def load(self) -> None:
        if FAVOURITES_FILE.exists():
            try:
                data = json.loads(FAVOURITES_FILE.read_text(encoding="utf-8"))
                self._groups = data if isinstance(data, dict) else {}
            except Exception:
                self._groups = {}
        else:
            self._groups = dict(DEFAULT_GROUPS)

    def save(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        FAVOURITES_FILE.write_text(
            json.dumps(self._groups, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    # ── CRUD ─────────────────────────────────────────────────────────────────

    def group_names(self) -> list[str]:
        return list(self._groups.keys())

    def get_group(self, name: str) -> list[str]:
        return list(self._groups.get(name, []))

    def create_group(self, name: str) -> None:
        if name not in self._groups:
            self._groups[name] = []
            self.save()

    def delete_group(self, name: str) -> None:
        self._groups.pop(name, None)
        self.save()

    def add_camera(self, group: str, camera_id: str) -> None:
        if group not in self._groups:
            self._groups[group] = []
        if camera_id not in self._groups[group]:
            self._groups[group].append(camera_id)
            self.save()

    def remove_camera(self, group: str, camera_id: str) -> None:
        if group in self._groups:
            self._groups[group] = [c for c in self._groups[group] if c != camera_id]
            self.save()

    def rename_group(self, old: str, new: str) -> None:
        if old in self._groups and new not in self._groups:
            self._groups[new] = self._groups.pop(old)
            self.save()

    def is_favourite(self, camera_id: str) -> bool:
        return any(camera_id in ids for ids in self._groups.values())

    def patrol_next(self, group: str, current_id: Optional[str]) -> Optional[str]:
        ids = self.get_group(group)
        if not ids:
            return None
        if current_id not in ids:
            return ids[0]
        idx = ids.index(current_id)
        return ids[(idx + 1) % len(ids)]

    def patrol_prev(self, group: str, current_id: Optional[str]) -> Optional[str]:
        ids = self.get_group(group)
        if not ids:
            return None
        if current_id not in ids:
            return ids[-1]
        idx = ids.index(current_id)
        return ids[(idx - 1) % len(ids)]
