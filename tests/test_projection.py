"""Lat/lon projection accuracy tests."""
import pytest
from trafficnerd.geo.projection import project, unproject, GridCell


def test_project_bounds():
    # Top-left of London bounding box
    cell = project(51.69, -0.51, 100, 50)
    assert cell.col == 0
    assert cell.row == 0


def test_project_bottom_right():
    cell = project(51.28, 0.33, 100, 50)
    assert cell.col == 99
    assert cell.row == 49


def test_project_centre():
    # Central London ~51.5, -0.1
    cell = project(51.5, -0.1, 100, 50)
    assert 40 < cell.col < 60
    assert 20 < cell.row < 35


def test_project_clamp():
    # Out-of-bounds coordinates should clamp
    cell = project(60.0, 5.0, 100, 50)
    assert 0 <= cell.col <= 99
    assert 0 <= cell.row <= 49


def test_unproject_roundtrip():
    cols, rows = 200, 80
    original_lat, original_lon = 51.5, -0.12
    cell = project(original_lat, original_lon, cols, rows)
    lat_back, lon_back = unproject(cell.col, cell.row, cols, rows)
    # Allow for grid discretization error
    assert abs(lat_back - original_lat) < 0.02
    assert abs(lon_back - original_lon) < 0.01
