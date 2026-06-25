"""Favourites CRUD and JSON persistence round-trips."""
import json
import pytest
from pathlib import Path
from trafficnerd.state.favourites import FavouritesState


@pytest.fixture
def fav(tmp_path, monkeypatch):
    """FavouritesState backed by a temp directory."""
    import trafficnerd.state.favourites as fav_mod
    monkeypatch.setattr(fav_mod, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(fav_mod, "FAVOURITES_FILE", tmp_path / "favourites.json")
    return FavouritesState()


def test_create_group(fav):
    fav.create_group("Morning Commute")
    assert "Morning Commute" in fav.group_names()


def test_add_remove_camera(fav):
    fav.create_group("Test")
    fav.add_camera("Test", "cam_001")
    assert "cam_001" in fav.get_group("Test")
    fav.remove_camera("Test", "cam_001")
    assert "cam_001" not in fav.get_group("Test")


def test_is_favourite(fav):
    fav.create_group("X")
    fav.add_camera("X", "cam_abc")
    assert fav.is_favourite("cam_abc")
    assert not fav.is_favourite("cam_xyz")


def test_delete_group(fav):
    fav.create_group("Temp")
    fav.delete_group("Temp")
    assert "Temp" not in fav.group_names()


def test_rename_group(fav):
    fav.create_group("Old Name")
    fav.add_camera("Old Name", "c1")
    fav.rename_group("Old Name", "New Name")
    assert "New Name" in fav.group_names()
    assert "Old Name" not in fav.group_names()
    assert "c1" in fav.get_group("New Name")


def test_persistence(fav, tmp_path, monkeypatch):
    import trafficnerd.state.favourites as fav_mod
    fav.create_group("Persist")
    fav.add_camera("Persist", "cam_p1")
    fav.save()
    fav2 = FavouritesState()
    assert "Persist" in fav2.group_names()
    assert "cam_p1" in fav2.get_group("Persist")


def test_patrol_next(fav):
    fav.create_group("Route")
    for i in range(3):
        fav.add_camera("Route", f"cam_{i}")
    assert fav.patrol_next("Route", "cam_0") == "cam_1"
    assert fav.patrol_next("Route", "cam_2") == "cam_0"  # wraps


def test_patrol_prev(fav):
    fav.create_group("Route")
    for i in range(3):
        fav.add_camera("Route", f"cam_{i}")
    assert fav.patrol_prev("Route", "cam_0") == "cam_2"  # wraps


def test_no_duplicate_cameras(fav):
    fav.create_group("G")
    fav.add_camera("G", "cam_1")
    fav.add_camera("G", "cam_1")
    assert fav.get_group("G").count("cam_1") == 1
