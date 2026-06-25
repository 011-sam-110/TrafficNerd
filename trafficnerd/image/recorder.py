"""Time-lapse frame capture, cache management, and GIF export."""
from __future__ import annotations

import io
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

CACHE_DIR = Path.home() / ".cache" / "trafficnerd"
MAX_AGE_HOURS = 24
MAX_DISK_MB = 500
MAX_DISK_BYTES = MAX_DISK_MB * 1024 * 1024


def _camera_dir(camera_id: str) -> Path:
    safe_id = camera_id.replace("/", "_").replace("\\", "_")
    return CACHE_DIR / "timelapse" / safe_id


def save_frame(camera_id: str, image_bytes: bytes) -> Path:
    """Write a JPEG frame to the timelapse cache. Returns the saved path."""
    d = _camera_dir(camera_id)
    d.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = d / f"{ts}.jpg"
    path.write_bytes(image_bytes)
    _prune(camera_id)
    return path


def list_frames(camera_id: str) -> list[Path]:
    """Return sorted list of cached frame paths for a camera."""
    d = _camera_dir(camera_id)
    if not d.exists():
        return []
    return sorted(d.glob("*.jpg"))


def load_frame(path: Path) -> Optional[bytes]:
    try:
        return path.read_bytes()
    except Exception:
        return None


def frame_timestamp(path: Path) -> Optional[datetime]:
    try:
        return datetime.strptime(path.stem, "%Y%m%d_%H%M%S")
    except ValueError:
        return None


def find_ghost_frame(
    camera_id: str, reference_time: datetime
) -> Optional[bytes]:
    """Find the frame from ~24h ago (±15 min) for ghost mode."""
    target = reference_time - timedelta(hours=24)
    frames = list_frames(camera_id)
    best: Optional[Path] = None
    best_diff = float("inf")
    for f in frames:
        ts = frame_timestamp(f)
        if ts is None:
            continue
        diff = abs((ts - target).total_seconds())
        if diff < best_diff and diff < 900:  # within 15 min
            best_diff = diff
            best = f
    return load_frame(best) if best else None


def export_gif(camera_id: str, output_path: Path, fps: float = 5.0) -> bool:
    """Export all cached frames as an animated GIF. Returns True on success."""
    try:
        from PIL import Image  # type: ignore
    except ImportError:
        return False
    frames = list_frames(camera_id)
    if len(frames) < 2:
        return False
    try:
        pil_frames: list[Image.Image] = []
        for f in frames:
            data = load_frame(f)
            if data:
                pil_frames.append(Image.open(io.BytesIO(data)).convert("P"))
        if not pil_frames:
            return False
        duration_ms = int(1000 / fps)
        pil_frames[0].save(
            output_path,
            save_all=True,
            append_images=pil_frames[1:],
            loop=0,
            duration=duration_ms,
        )
        return True
    except Exception:
        return False


def _prune(camera_id: str) -> None:
    """Delete frames older than MAX_AGE_HOURS; enforce total disk cap."""
    d = _camera_dir(camera_id)
    cutoff = time.time() - MAX_AGE_HOURS * 3600
    for f in list(d.glob("*.jpg")):
        if f.stat().st_mtime < cutoff:
            f.unlink(missing_ok=True)
    # Enforce disk cap across all timelapse dirs
    tl_dir = CACHE_DIR / "timelapse"
    all_frames = sorted(tl_dir.rglob("*.jpg"), key=lambda p: p.stat().st_mtime)
    total = sum(f.stat().st_size for f in all_frames if f.exists())
    while total > MAX_DISK_BYTES and all_frames:
        oldest = all_frames.pop(0)
        if oldest.exists():
            total -= oldest.stat().st_size
            oldest.unlink(missing_ok=True)
