"""The pilot: for a few long paths, hour by hour, what was heard and what each predictor gives.

A path joins two circles on the map. What was heard is every spot between a station in one circle and a
skimmer in the other, in either direction, from the base table. The observable is the highest band with a
spot in the hour.

The MUF of the path is worked out by the classical control-point method (mufval.geo.control_points): at each
control point MUF(3000) = foF2 x M(3000)F2, the MUF for a hop of 4000 km is 1.1 times that, and the MUF of the
path is the lower of the control points. The short way and the long way are both worked out. Two predictors,
which differ only in the foF2 put at the control points:

    med   the monthly median of the CCIR maps (mufval.median)
    tec   that median times the square root of TEC over the median TEC of the 15 days before (mufval.tecgrid),
          after Gulyaeva et al. (2026), doi:10.1029/2025JA034160

Gyrofrequency, the E layer and anything between the control points are not taken into account.
"""

import datetime as dt
from pathlib import Path

import duckdb
import numpy as np

from . import geo, median, paths, tecgrid

# name: (first end, second end); each end (label, lat, lon, radius in km)
PATHS = {
    "lu-paris":   (("Buenos Aires", -34.6, -58.4, 500), ("Paris", 48.9, 2.3, 300)),
    "lu-newyork": (("Buenos Aires", -34.6, -58.4, 500), ("New York", 40.7, -74.0, 300)),
    "lu-tokyo":   (("Buenos Aires", -34.6, -58.4, 500), ("Tokyo", 35.7, 139.7, 300)),
}
BAND_MHZ = {"15m": 21.0, "10m": 28.0}
FACTOR_4000 = 1.1       # MUF for a hop of 4000 km over MUF(3000)
WINDOW = tecgrid.WINDOW


def _short_hop(km: float) -> float:
    """Share of the way from the MUF at zero distance to the MUF at 4000 km, for a hop of km (0 to 4000)."""
    d = float(np.clip(km, 0, geo.HOP))
    if d < 800:
        return 1.64e-7 * d * d
    return 1.26e-14 * d ** 4 - 1.3e-10 * d ** 3 + 4.1e-7 * d * d - 1.2e-4 * d


def hop_muf(fof2, m3000, hop_km: float):
    """MUF of one hop of hop_km with the layer described by foF2 and M(3000)F2 at its control point."""
    far = FACTOR_4000 * fof2 * m3000
    if hop_km >= geo.HOP:
        return far
    return fof2 + (far - fof2) * _short_hop(hop_km)


def rolling_ratio(days: np.ndarray, series: np.ndarray, window: int = WINDOW, least: int = 10) -> np.ndarray:
    """series[day, hour] over the median of the `window` days before each day, hour by hour. NaN where fewer
    than `least` of those days are there."""
    index = {day: i for i, day in enumerate(days.astype(object))}
    ratio = np.full(series.shape, np.nan, dtype=np.float32)
    for day, i in index.items():
        rows = [index[d] for d in (day - dt.timedelta(days=k) for k in range(1, window + 1)) if d in index]
        if len(rows) >= least:
            ratio[i] = series[i] / np.nanmedian(series[rows], axis=0)
    return ratio


def predict(name: str, years, tec_file: Path = tecgrid.TARGET, median_file: Path = median.TARGET) -> dict:
    """{way: {"points", "hop", "length", "med": [day, hour], "tec": [day, hour]}, "days": dates} for a path."""
    first, second = PATHS[name]
    a, b = first[1:3], second[1:3]
    tec = np.load(tec_file)
    med = median.Median(median_file)
    tec_days = tec["days"].astype(object)
    days = np.array([d for d in tec_days if d.year in set(years)], dtype=object)
    row_of = {day: i for i, day in enumerate(tec_days)}
    rows = [row_of[d] for d in days]
    result = {"days": days}
    for way in (geo.SHORT, geo.LONG):
        points, hop, length = geo.control_points(a, b, way)
        by_point = {"med": [], "tec": []}
        for lat, lon in points:
            ratio = rolling_ratio(tec["days"], geo.sample(tec["tec"], tec["lat"], tec["lon"], lat, lon))[rows]
            fo = np.empty((len(days), 24), dtype=np.float32)
            m3 = np.empty_like(fo)
            for (year, month) in sorted({(d.year, d.month) for d in days}):
                fof2, m3000 = med.month(year, month)
                pick = np.array([d.year == year and d.month == month for d in days])
                fo[pick] = geo.sample(fof2, med.lat, med.lon, lat, lon)
                m3[pick] = geo.sample(m3000, med.lat, med.lon, lat, lon)
            by_point["med"].append(hop_muf(fo, m3, hop))
            by_point["tec"].append(hop_muf(fo * np.sqrt(ratio), m3, hop))
        result[way] = {"points": points, "hop": hop, "length": length,
                       "med": np.min(by_point["med"], axis=0), "tec": np.min(by_point["tec"], axis=0)}
    return result


def heard(name: str, years, spots_file: Path) -> dict:
    """{(day, hour): {band: (spots, best SNR)}} between the two circles of a path, in either direction."""
    (_, lat1, lon1, r1), (_, lat2, lon2, r2) = PATHS[name]
    con = duckdb.connect()
    con.sql("""
        CREATE MACRO glat(g) AS (ascii(substr(g, 2, 1)) - 65) * 10 - 90 + CAST(substr(g, 4, 1) AS INT) + 0.5;
        CREATE MACRO glon(g) AS (ascii(substr(g, 1, 1)) - 65) * 20 - 180 + CAST(substr(g, 3, 1) AS INT) * 2 + 1.0;
        CREATE MACRO km(lat1, lon1, lat2, lon2) AS 2 * 6371 * asin(sqrt(
          pow(sin(radians(lat2 - lat1) / 2), 2) +
          cos(radians(lat1)) * cos(radians(lat2)) * pow(sin(radians(lon2 - lon1) / 2), 2)));
    """)
    rows = con.sql(f"""
        WITH cells AS (
          SELECT g, km(glat(g), glon(g), {lat1}, {lon1}) <= {r1} AS in1, km(glat(g), glon(g), {lat2}, {lon2}) <= {r2} AS in2
          FROM (SELECT DISTINCT dx_grid AS g FROM '{spots_file}' UNION SELECT DISTINCT de_grid FROM '{spots_file}')
        )
        SELECT s.day, s.utc_hour, s.band, sum(s.spots), max(s.max_db)
        FROM '{spots_file}' s JOIN cells x ON x.g = s.dx_grid JOIN cells e ON e.g = s.de_grid
        WHERE year(s.day) IN ({", ".join(str(y) for y in years)})
          AND ((x.in1 AND e.in2) OR (x.in2 AND e.in1))
        GROUP BY ALL
    """).fetchall()
    table = {}
    for day, hour, band, spots, best in rows:
        table.setdefault((day, int(hour)), {})[band] = (int(spots), int(best))
    return table


def top_band(bands: dict):
    """The highest band among those with a spot, or None."""
    return max(bands, key=lambda band: BAND_MHZ[band]) if bands else None


def summary(name: str, years, spots_file: Path, median_file: Path = median.TARGET) -> list:
    """Rows (year, band, hours, share explained and median margin for each predictor, share only by the long
    way) over the hours in which that band was the highest heard. The margin is the MUF predicted (the better
    of the two ways) over the frequency of the band; an hour is explained when the margin is at least 1."""
    predicted = predict(name, years, median_file=median_file)
    seen = heard(name, years, spots_file)
    row_of = {day: i for i, day in enumerate(predicted["days"])}
    cases = {}
    for (day, hour), bands in seen.items():
        band = top_band(bands)
        if day not in row_of:
            continue
        i = row_of[day]
        values = {key: (predicted[geo.SHORT][key][i, hour], predicted[geo.LONG][key][i, hour]) for key in ("med", "tec")}
        cases.setdefault((day.year, band), []).append(values)
    rows = []
    for (year, band), some in sorted(cases.items()):
        mhz = BAND_MHZ[band]
        row = [year, band, len(some)]
        for key in ("med", "tec"):
            best = np.array([np.nanmax(v[key]) if not np.all(np.isnan(v[key])) else np.nan for v in some]) / mhz
            ok = ~np.isnan(best)
            row += [float((best[ok] >= 1).mean()) if ok.any() else np.nan, float(np.median(best[ok])) if ok.any() else np.nan]
        only_long = np.array([(v["tec"][1] >= mhz) and not (v["tec"][0] >= mhz) for v in some])
        rows.append(row + [float(only_long.mean())])
    return rows, predicted
