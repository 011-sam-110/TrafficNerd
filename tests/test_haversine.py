"""Haversine distance and bearing accuracy tests."""
import pytest
import math
from trafficnerd.geo.haversine import haversine, bearing, bearing_label, compass_label


def test_zero_distance():
    assert haversine(51.5, -0.1, 51.5, -0.1) == pytest.approx(0.0, abs=0.01)


def test_known_distance():
    # London Bridge to Tower Bridge: ~890m straight-line
    dist = haversine(51.5079, -0.0877, 51.5055, -0.0754)
    assert 800 < dist < 1000


def test_bearing_north():
    # Moving due north: bearing should be ~0
    b = bearing(51.5, -0.1, 51.6, -0.1)
    assert b == pytest.approx(0.0, abs=1.0)


def test_bearing_east():
    b = bearing(51.5, -0.1, 51.5, 0.0)
    assert b == pytest.approx(90.0, abs=2.0)


def test_compass_label():
    assert compass_label(0) == "N"
    assert compass_label(90) == "E"
    assert compass_label(180) == "S"
    assert compass_label(270) == "W"
    assert compass_label(45) == "NE"


def test_bearing_label_format():
    lbl = bearing_label(51.5079, -0.0877, 51.5055, -0.0754)
    assert "m" in lbl or "km" in lbl
    parts = lbl.split()
    assert len(parts) == 2
