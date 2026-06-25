from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Optional

import httpx

from .models import Camera, Disruption, TubeLineStatus

TFL_BASE = "https://api.tfl.gov.uk"
S3_IMAGE = "https://s3-eu-west-1.amazonaws.com/jamcams.tfl.gov.uk/{camera_id}.jpg"
CACHE_DIR = Path.home() / ".cache" / "trafficnerd"

TFL_LINE_COLORS: dict[str, str] = {
    "bakerloo": "#B36305",
    "central": "#E32017",
    "circle": "#FFD300",
    "district": "#00782A",
    "hammersmith-city": "#F3A9BB",
    "jubilee": "#A0A5A9",
    "metropolitan": "#9B0056",
    "northern": "#000000",
    "piccadilly": "#003688",
    "victoria": "#0098D4",
    "waterloo-city": "#95CDBA",
    "elizabeth": "#6950A1",
    "dlr": "#00A4A7",
    "london-overground": "#EE7C0E",
    "tram": "#84B817",
}


class TfLClient:
    def __init__(self) -> None:
        self._client: Optional[httpx.AsyncClient] = None
        self.offline = False

    async def __aenter__(self) -> TfLClient:
        self._client = httpx.AsyncClient(timeout=15.0, follow_redirects=True)
        return self

    async def __aexit__(self, *args: object) -> None:
        if self._client:
            await self._client.aclose()

    # ------------------------------------------------------------------
    # Public fetch methods
    # ------------------------------------------------------------------

    async def fetch_cameras(self) -> list[Camera]:
        assert self._client
        try:
            resp = await self._client.get(f"{TFL_BASE}/Place/Type/JamCam")
            resp.raise_for_status()
            cameras = self._parse_cameras(resp.json())
            self._cache_cameras(cameras)
            self.offline = False
            return cameras
        except Exception:
            self.offline = True
            return self._load_cached_cameras()

    async def fetch_disruptions(self) -> list[Disruption]:
        assert self._client
        try:
            resp = await self._client.get(f"{TFL_BASE}/Road/all/Disruption")
            resp.raise_for_status()
            return self._parse_disruptions(resp.json())
        except Exception:
            return []

    async def fetch_tube_status(self) -> list[TubeLineStatus]:
        assert self._client
        try:
            resp = await self._client.get(
                f"{TFL_BASE}/Line/Mode/tube,elizabeth-line,dlr,overground/Status"
            )
            resp.raise_for_status()
            return self._parse_tube_status(resp.json())
        except Exception:
            return []

    async def fetch_image_bytes(self, url: str) -> Optional[bytes]:
        assert self._client
        try:
            resp = await self._client.get(url)
            resp.raise_for_status()
            return resp.content
        except Exception:
            return None

    async def fetch_all(
        self,
    ) -> tuple[list[Camera], list[Disruption], list[TubeLineStatus]]:
        cameras, disruptions, tube = await asyncio.gather(
            self.fetch_cameras(),
            self.fetch_disruptions(),
            self.fetch_tube_status(),
        )
        return cameras, disruptions, tube

    # ------------------------------------------------------------------
    # Parsers
    # ------------------------------------------------------------------

    def _parse_cameras(self, data: list[dict]) -> list[Camera]:
        cameras: list[Camera] = []
        for place in data:
            props = {
                p["key"]: p["value"]
                for p in place.get("additionalProperties", [])
            }
            raw_id: str = place.get("id", "")
            camera_id = raw_id.replace("JamCams_", "").lstrip("0") or raw_id
            image_url: str = props.get(
                "imageUrl", S3_IMAGE.format(camera_id=raw_id.replace("JamCams_", ""))
            )
            available_raw = props.get("available", "True")
            available = str(available_raw).lower() not in ("false", "0", "no")
            cameras.append(
                Camera(
                    id=raw_id,
                    common_name=place.get("commonName", "Unknown"),
                    lat=float(place.get("lat", 0.0)),
                    lon=float(place.get("lon", 0.0)),
                    available=available,
                    image_url=image_url,
                )
            )
        return cameras

    def _parse_disruptions(self, data: list[dict]) -> list[Disruption]:
        disruptions: list[Disruption] = []
        for d in data:
            geo = d.get("geography") or {}
            coords = (geo.get("coordinates") or [[]])[0] if geo else []
            lat = float(coords[1]) if len(coords) > 1 else None
            lon = float(coords[0]) if len(coords) > 0 else None
            disruptions.append(
                Disruption(
                    id=d.get("id", ""),
                    category=d.get("category", ""),
                    severity=d.get("severity", ""),
                    description=d.get("comments", d.get("description", "")),
                    lat=lat,
                    lon=lon,
                    start_date=d.get("startDateTime"),
                )
            )
        return disruptions

    def _parse_tube_status(self, data: list[dict]) -> list[TubeLineStatus]:
        statuses: list[TubeLineStatus] = []
        for line in data:
            line_id: str = line.get("id", "")
            name: str = line.get("name", "")
            line_statuses = line.get("lineStatuses", [])
            status = (
                line_statuses[0].get("statusSeverityDescription", "Unknown")
                if line_statuses
                else "Unknown"
            )
            color = TFL_LINE_COLORS.get(line_id, "#AAAAAA")
            statuses.append(TubeLineStatus(id=line_id, name=name, status=status, color=color))
        return statuses

    # ------------------------------------------------------------------
    # Cache helpers
    # ------------------------------------------------------------------

    def _cache_cameras(self, cameras: list[Camera]) -> None:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        (CACHE_DIR / "cameras.json").write_text(
            json.dumps([c.model_dump() for c in cameras], ensure_ascii=False),
            encoding="utf-8",
        )

    def _load_cached_cameras(self) -> list[Camera]:
        cache_file = CACHE_DIR / "cameras.json"
        if cache_file.exists():
            try:
                data: list[dict] = json.loads(cache_file.read_text(encoding="utf-8"))
                return [Camera(**d) for d in data]
            except Exception:
                pass
        return []
