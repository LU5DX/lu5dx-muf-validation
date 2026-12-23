"""Geometry on the globe."""

import math

import pytest

from mufval import geo

BUENOS_AIRES = (-34.6, -58.4)
NEW_YORK = (40.7, -74.0)
TOKYO = (35.7, 139.7)


def test_grid_centre():
    assert geo.grid_centre("GF05") == (-34.5, -59.0)
    assert geo.grid_centre("jo22") == (52.5, 5.0)


def test_distance_of_a_quarter_of_the_equator():
    assert geo.distance(0, 0, 0, 90) == pytest.approx(math.pi / 2 * geo.EARTH)


def test_distance_is_the_same_both_ways():
    assert geo.distance(*BUENOS_AIRES, *NEW_YORK) == pytest.approx(geo.distance(*NEW_YORK, *BUENOS_AIRES))
    assert 8400 < geo.distance(*BUENOS_AIRES, *NEW_YORK) < 8650


def test_destination_undoes_bearing_and_distance():
    for a, b in ((BUENOS_AIRES, NEW_YORK), (NEW_YORK, TOKYO), (TOKYO, BUENOS_AIRES)):
        lat, lon = geo.destination(*a, geo.bearing(*a, *b), geo.distance(*a, *b))
        assert geo.distance(lat, lon, *b) < 1.0


def test_one_control_point_in_the_middle_of_a_short_path():
    a, b = (40.0, -3.0), (52.0, 13.0)
    points, hop, length = geo.control_points(a, b)
    assert len(points) == 1 and hop == length == pytest.approx(geo.distance(*a, *b))
    assert geo.distance(*a, *points[0]) == pytest.approx(length / 2, abs=1.0)
    assert geo.distance(*b, *points[0]) == pytest.approx(length / 2, abs=1.0)


def test_two_control_points_on_a_long_path():
    points, hop, length = geo.control_points(BUENOS_AIRES, NEW_YORK)
    assert len(points) == 2 and hop == geo.HOP
    assert geo.distance(*BUENOS_AIRES, *points[0]) == pytest.approx(geo.HOP / 2, abs=1.0)
    assert geo.distance(*NEW_YORK, *points[1]) == pytest.approx(geo.HOP / 2, abs=1.0)


def test_short_and_long_path_make_the_whole_circle():
    _, _, short = geo.control_points(BUENOS_AIRES, TOKYO)
    points, _, long = geo.control_points(BUENOS_AIRES, TOKYO, geo.LONG)
    assert short + long == pytest.approx(geo.AROUND)
    # the long path leaves each end away from the other end
    assert geo.distance(*points[0], *TOKYO) > geo.distance(*BUENOS_AIRES, *TOKYO)
