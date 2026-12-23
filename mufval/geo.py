"""Geometry on the globe: great circles, the control points of a path and the reading of a map at a point."""

import numpy as np

EARTH = 6371.0                  # km
AROUND = 2 * np.pi * EARTH      # km, the whole great circle
HOP = 4000.0                    # km, the longest single hop by the F2 layer taken here
SHORT, LONG = "short", "long"


def grid_centre(grid: str):
    """(lat, lon) of the centre of a four-character Maidenhead locator."""
    grid = grid.upper()
    lon = (ord(grid[0]) - 65) * 20 - 180 + int(grid[2]) * 2 + 1.0
    lat = (ord(grid[1]) - 65) * 10 - 90 + int(grid[3]) + 0.5
    return lat, lon


def distance(lat1, lon1, lat2, lon2) -> float:
    """Great-circle distance in km (the short path)."""
    p1, p2, dl = np.radians(lat1), np.radians(lat2), np.radians(lon2 - lon1)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return float(2 * EARTH * np.arcsin(np.sqrt(a)))


def bearing(lat1, lon1, lat2, lon2) -> float:
    """Initial bearing in degrees from the first point to the second, the short path."""
    p1, p2, dl = np.radians(lat1), np.radians(lat2), np.radians(lon2 - lon1)
    y = np.sin(dl) * np.cos(p2)
    x = np.cos(p1) * np.sin(p2) - np.sin(p1) * np.cos(p2) * np.cos(dl)
    return float(np.degrees(np.arctan2(y, x)) % 360)


def destination(lat, lon, bearing_deg, km):
    """(lat, lon) reached from a point along a bearing after a distance."""
    p1, l1, b, d = np.radians(lat), np.radians(lon), np.radians(bearing_deg), km / EARTH
    p2 = np.arcsin(np.sin(p1) * np.cos(d) + np.cos(p1) * np.sin(d) * np.cos(b))
    l2 = l1 + np.arctan2(np.sin(b) * np.sin(d) * np.cos(p1), np.cos(d) - np.sin(p1) * np.sin(p2))
    return float(np.degrees(p2)), float((np.degrees(l2) + 180) % 360 - 180)


def control_points(a, b, way: str = SHORT):
    """(points, hop in km, length of the path in km) for the path from a to b, each a (lat, lon).

    Up to 4000 km there is one control point, in the middle, and the hop is the whole path. Beyond that there
    are two, 2000 km from each end, each for a hop of 4000 km. The long path goes round the other side of the
    globe and always has two.
    """
    short = distance(*a, *b)
    out, back = bearing(*a, *b), bearing(*b, *a)
    if way == SHORT:
        if short <= HOP:
            return [destination(*a, out, short / 2)], short, short
        return [destination(*a, out, HOP / 2), destination(*b, back, HOP / 2)], HOP, short
    return [destination(*a, out + 180, HOP / 2), destination(*b, back + 180, HOP / 2)], HOP, AROUND - short


def sample(cube: np.ndarray, lat_axis: np.ndarray, lon_axis: np.ndarray, lat: float, lon: float) -> np.ndarray:
    """The values of cube[..., lat, lon] at a point, between the four cells around it (bilinear)."""
    fi = np.clip((lat - lat_axis[0]) / (lat_axis[1] - lat_axis[0]), 0, lat_axis.size - 1)
    fj = np.clip((lon - lon_axis[0]) / (lon_axis[1] - lon_axis[0]), 0, lon_axis.size - 1)
    i0, j0 = int(min(np.floor(fi), lat_axis.size - 2)), int(min(np.floor(fj), lon_axis.size - 2))
    wi, wj = fi - i0, fj - j0
    return ((1 - wi) * (1 - wj) * cube[..., i0, j0] + (1 - wi) * wj * cube[..., i0, j0 + 1]
            + wi * (1 - wj) * cube[..., i0 + 1, j0] + wi * wj * cube[..., i0 + 1, j0 + 1])


def along(a, b, way: str = SHORT):
    """(length in km, function of a distance in km from a that gives the point there) for the path from a to b."""
    short = distance(*a, *b)
    out = bearing(*a, *b)
    if way == SHORT:
        return short, lambda km: destination(*a, out, km)
    return AROUND - short, lambda km: destination(*a, out + 180, km)
