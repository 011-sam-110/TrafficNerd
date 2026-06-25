"""Pydantic model validation tests."""
import pytest
from trafficnerd.api.models import Camera, Disruption, TubeLineStatus


def test_camera_defaults():
    cam = Camera(id="JamCams_123", common_name="Test Camera", lat=51.5, lon=-0.1, image_url="https://example.com/img.jpg")
    assert cam.available is True
    assert cam.disruption_nearby is False


def test_camera_unavailable():
    cam = Camera(id="x", common_name="Broken", lat=51.0, lon=0.0, available=False, image_url="")
    assert not cam.available


def test_disruption_optional_coords():
    d = Disruption(id="d1", category="Road Works", severity="Minor", description="Digging")
    assert d.lat is None
    assert d.lon is None


def test_tube_line_status():
    t = TubeLineStatus(id="central", name="Central", status="Good Service", color="#E32017")
    assert t.color == "#E32017"
    assert t.status == "Good Service"


def test_camera_round_trip():
    cam = Camera(id="JamCams_01", common_name="Bridge Rd", lat=51.5074, lon=-0.1278,
                 available=True, image_url="https://example.com/1.jpg", disruption_nearby=True)
    d = cam.model_dump()
    cam2 = Camera(**d)
    assert cam2.id == cam.id
    assert cam2.disruption_nearby is True
