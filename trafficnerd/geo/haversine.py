"""Distance and bearing between GPS coordinates."""
from __future__ import annotations

import math

EARTH_RADIUS_M = 6_371_000


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return distance in metres between two GPS coordinates."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return initial bearing in degrees (0–360) from point 1 to point 2."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dlambda = math.radians(lon2 - lon1)
    x = math.sin(dlambda) * math.cos(phi2)
    y = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(dlambda)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


_COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def compass_label(deg: float) -> str:
    """Convert bearing degrees to 8-point compass label."""
    return _COMPASS[round(deg / 45) % 8]


def bearing_label(lat1: float, lon1: float, lat2: float, lon2: float) -> str:
    """Return e.g. '140m SE' between two points."""
    dist = haversine(lat1, lon1, lat2, lon2)
    deg = bearing(lat1, lon1, lat2, lon2)
    label = compass_label(deg)
    if dist < 1000:
        return f"{int(dist)}m {label}"
    return f"{dist / 1000:.1f}km {label}"
