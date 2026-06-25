"""Ray-casting geofence hit-test edge cases."""
import pytest
from trafficnerd.geo.geofence import point_in_polygon, DrawState


# Simple square polygon: (0,0),(0,2),(2,2),(2,0)
SQUARE = [(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)]


def test_point_inside_square():
    assert point_in_polygon(1.0, 1.0, SQUARE) is True


def test_point_outside_square():
    assert point_in_polygon(3.0, 3.0, SQUARE) is False


def test_point_on_edge_left():
    # Behaviour on edges is implementation-defined; shouldn't crash
    result = point_in_polygon(0.0, 1.0, SQUARE)
    assert isinstance(result, bool)


def test_degenerate_polygon():
    assert point_in_polygon(0.0, 0.0, []) is False
    assert point_in_polygon(0.0, 0.0, [(0, 0), (1, 1)]) is False


def test_triangle():
    tri = [(0.0, 0.0), (4.0, 0.0), (2.0, 4.0)]
    assert point_in_polygon(2.0, 2.0, tri) is True
    assert point_in_polygon(0.5, 3.5, tri) is False


def test_draw_state_lifecycle():
    ds = DrawState()
    ds.start(10, 10)
    assert ds.active is True
    ds.move(2, 0)
    assert ds.cursor_col == 12
    ds.drop_vertex()
    assert len(ds.vertices) == 1
    ds.move(0, 3)
    ds.drop_vertex()
    ds.move(-2, 0)
    ds.drop_vertex()
    verts = ds.close()
    assert len(verts) == 3
    assert not ds.active


def test_draw_cancel():
    ds = DrawState()
    ds.start(5, 5)
    ds.drop_vertex()
    ds.cancel()
    assert not ds.active
    assert ds.vertices == []
