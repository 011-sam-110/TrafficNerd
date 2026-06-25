"""CLI entry point with argparse deep-link flags."""
from __future__ import annotations

import argparse
import sys
from typing import Optional


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="trafficnerd",
        description="London Traffic Intelligence Console — 900 live JamCam feeds",
    )
    parser.add_argument(
        "--camera",
        metavar="NAME",
        help="Jump directly to a named camera (e.g. \"Blackfriars Bridge\")",
    )
    parser.add_argument(
        "--near",
        metavar="LAT,LON",
        help="Pre-select the camera nearest to a GPS coordinate (e.g. 51.5074,-0.1278)",
    )
    parser.add_argument(
        "--grid",
        metavar="CAM1,CAM2,...",
        help="Open a camera grid with the specified cameras (comma-separated names/IDs)",
    )
    parser.add_argument(
        "--situation",
        action="store_true",
        help="Launch directly into Situation Room mode",
    )
    parser.add_argument(
        "--watch",
        metavar="GROUP",
        help="Activate watch mode for a named favourites group",
    )
    parser.add_argument(
        "--notify",
        action="store_true",
        help="Send OS-level notifications when watch mode fires (requires --watch)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    near: Optional[tuple[float, float]] = None
    if args.near:
        try:
            lat_s, lon_s = args.near.split(",", 1)
            near = (float(lat_s.strip()), float(lon_s.strip()))
        except ValueError:
            print(f"Invalid --near value: {args.near!r} — expected LAT,LON", file=sys.stderr)
            sys.exit(1)

    grid_cameras: list[str] = []
    if args.grid:
        grid_cameras = [c.strip() for c in args.grid.split(",") if c.strip()]

    from .ui.app import TrafficNerdApp

    app = TrafficNerdApp(
        initial_camera=args.camera,
        near=near,
        grid_cameras=grid_cameras,
        situation_mode=args.situation,
        watch_group=args.watch,
        notify_watch=args.notify,
    )
    app.run()


if __name__ == "__main__":
    main()
