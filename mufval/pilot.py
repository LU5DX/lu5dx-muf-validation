"""The pilot: for a few long paths, hour by hour, what was heard and what each predictor gives.

A path joins two circles on the map. What was heard is every spot between a station in one circle and a
skimmer in the other, in either direction, from the base table. The observable is the highest band with a
spot in the hour.

The MUF of the path is worked out at control points, in one of three ways (see predict): a simple one, with
points 2000 km from each end and 1.1 foF2 M(3000)F2 at each; that of Recommendation ITU-R P.1240-2
(mufval.itu), with points half a hop from each end; and the same at the middle of every hop. The MUF of the
path is the lower of the control points. The short way and the long way are both worked out. Two predictors,
which differ only in the foF2 put at the control points:

    med   the monthly median of the CCIR maps (mufval.median)
    tec   that median times the square root of TEC over the median TEC of the 15 days before (mufval.tecgrid),
          after Gulyaeva et al. (2026), doi:10.1029/2025JA034160

Modes by the E layer and the extraordinary wave are not taken into account.
"""

import datetime as dt
from pathlib import Path

import duckdb
import numpy as np

from . import geo, itu, median, paths, tecgrid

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


def rolling_ratio_fast(series: np.ndarray, window: int = WINDOW, least: int = 10) -> np.ndarray:
    """The same as rolling_ratio for a series whose rows are consecutive days (a day without a map being a
    row of NaN), worked out for all the days at once. NaN where fewer than `least` of the days before have a
    value."""
    padded = np.concatenate([np.full((window,) + series.shape[1:], np.nan, dtype=series.dtype), series])
    before = np.lib.stride_tricks.sliding_window_view(padded, window, axis=0)[:series.shape[0]]     # [day, hour, window]
    ordered = np.sort(before, axis=-1)                         # NaN go last
    count = (~np.isnan(before)).sum(axis=-1)
    low = np.take_along_axis(ordered, np.maximum((count - 1) // 2, 0)[..., None], axis=-1)[..., 0]
    high = np.take_along_axis(ordered, np.minimum(count // 2, window - 1)[..., None], axis=-1)[..., 0]
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio = series / ((low + high) / 2)
    ratio[count < least] = np.nan
    return ratio.astype(np.float32)


MUF_METHODS = ("simple", "p1240", "p1240-all")


class Ionosphere:
    """The TEC table and the median, read once, to work out the MUF of as many paths as needed."""

    def __init__(self, years, tec_file: Path = tecgrid.TARGET, median_file: Path = median.TARGET):
        tec = np.load(tec_file)
        self.tec_days, self.tec, self.lat, self.lon = tec["days"], tec["tec"], tec["lat"], tec["lon"]
        self.med = median.Median(median_file)
        every = self.tec_days.astype(object)
        self.days = np.array([d for d in every if d.year in set(years)], dtype=object)
        row_of = {day: i for i, day in enumerate(every)}
        self.rows = [row_of[d] for d in self.days]
        self.row_of = {day: i for i, day in enumerate(self.days)}
        months = sorted({(d.year, d.month) for d in self.days})
        self.picks = {key: np.array([d.year == key[0] and d.month == key[1] for d in self.days]) for key in months}
        self.cache = {}

    @classmethod
    def of_year(cls, year: int, median_file: Path = median.TARGET, folder: Path = tecgrid.YEARLY):
        """The same for one year, from the TEC table of that year (tecgrid.build_year), so that many years do
        not have to be in memory together."""
        sky = cls.__new__(cls)
        sky.tec_days, sky.lat, sky.lon, sky.tec = tecgrid.load_year(year, folder)
        sky.med = median.Median(median_file)
        every = sky.tec_days.astype(object)
        sky.days = np.array([d for d in every if d.year == year], dtype=object)
        row_of = {day: i for i, day in enumerate(every)}
        sky.rows = [row_of[d] for d in sky.days]
        sky.row_of = {day: i for i, day in enumerate(sky.days)}
        months = sorted({(d.year, d.month) for d in sky.days})
        sky.picks = {key: np.array([d.year == key[0] and d.month == key[1] for d in sky.days]) for key in months}
        sky.cache = {}
        sky.consecutive = True
        return sky

    def at(self, lat, lon, with_e: bool):
        """(median foF2, M3000, foE or None, TEC over its median): each [day, hour] at a point."""
        key = (round(lat, 3), round(lon, 3), with_e)
        if key not in self.cache:
            series = geo.sample(self.tec, self.lat, self.lon, lat, lon)
            ratio = (rolling_ratio_fast(series) if getattr(self, "consecutive", False)
                     else rolling_ratio(self.tec_days, series))[self.rows]
            fo = np.empty((len(self.days), 24), dtype=np.float32)
            m3 = np.empty_like(fo)
            fe = np.empty_like(fo) if with_e else None
            for (year, month), pick in self.picks.items():
                fof2, m3000 = self.med.month(year, month)
                fo[pick] = geo.sample(fof2, self.med.lat, self.med.lon, lat, lon)
                m3[pick] = geo.sample(m3000, self.med.lat, self.med.lon, lat, lon)
                if with_e:
                    fe[pick] = geo.sample(self.med.month_e(year, month), self.med.lat, self.med.lon, lat, lon)
            with np.errstate(invalid="ignore"):
                self.cache[key] = (fo, m3, fe, np.sqrt(ratio))       # no value where TEC or its median is not positive
        return self.cache[key]

    def path(self, a, b, muf: str = "simple", cap=None) -> dict:
        """{way: {"points", "hop", "length", "med": [day, hour], "tec": [day, hour]}} for the path from a to
        b, each (lat, lon). muf and cap as in predict."""
        if muf not in MUF_METHODS:
            raise SystemExit(f"unknown way of working out the MUF: {muf}")
        result = {}
        for way in (geo.SHORT, geo.LONG):
            if muf == "simple":
                points, hop, length = geo.control_points(a, b, way)
                by_point = {"med": [], "tec": []}
                for lat, lon in points:
                    fo, m3, _, root = self.at(lat, lon, False)
                    by_point["med"].append(hop_muf(fo, m3, hop))
                    by_point["tec"].append(hop_muf(fo * root, m3, hop))
                result[way] = {"points": points, "hop": hop, "length": length,
                               "med": np.min(by_point["med"], axis=0), "tec": np.min(by_point["tec"], axis=0)}
                continue
            length, point = geo.along(a, b, way)
            # the number of hops, from the longest hop of the median layer at the middle of the path; it is the
            # same for both predictors, which then differ only in the foF2 put at the same points
            fo, m3, fe, _ = self.at(*point(length / 2), True)
            hops = np.maximum(np.ceil(length / itu.layer(fo, m3, fe, cap)[1]), 1).astype(int)
            values = {"med": np.full(hops.shape, np.nan, dtype=np.float32), "tec": np.full(hops.shape, np.nan, dtype=np.float32)}
            shares = {}
            for n in np.unique(hops):
                n = int(n)
                where = hops == n
                shares[n] = float(where.mean())
                hop = length / n
                if n == 1:
                    places = [length / 2]
                elif muf == "p1240":
                    places = [hop / 2, length - hop / 2]
                else:
                    places = [(k + 0.5) * hop for k in range(n)]
                by_point = {"med": [], "tec": []}
                for km in places:
                    fo, m3, fe, root = self.at(*point(km), True)
                    distance = hop if n == 1 else None
                    by_point["med"].append(itu.muf(fo, m3, fe, distance, cap))
                    by_point["tec"].append(itu.muf(fo * root, m3, fe, distance, cap))
                for kind in values:
                    values[kind][where] = np.min(by_point[kind], axis=0)[where]
            usual = max(shares, key=shares.get)
            hop = length / usual
            places = [length / 2] if usual == 1 else [hop / 2, length - hop / 2]
            result[way] = {"points": [point(km) for km in places], "hop": hop, "length": length, "hops": shares,
                           "med": values["med"], "tec": values["tec"]}
        return result

    def best(self, a, b, muf: str = "simple", cap=None):
        """(median MUF, MUF with TEC): each [day, hour] in MHz, the better of the two ways round."""
        ways = self.path(a, b, muf, cap)
        with np.errstate(all="ignore"), __import__("warnings").catch_warnings():
            __import__("warnings").simplefilter("ignore", RuntimeWarning)
            return tuple(np.nanmax(np.stack([ways[geo.SHORT][kind], ways[geo.LONG][kind]]), axis=0) for kind in ("med", "tec"))


def predict(name: str, years, tec_file: Path = tecgrid.TARGET, median_file: Path = median.TARGET,
            muf: str = "simple", cap=None) -> dict:
    """{way: {"points", "hop", "length", "med": [day, hour], "tec": [day, hour]}, "days": dates} for a path.

    muf: how the MUF of the path is worked out.
      simple     control points 2000 km from each end, 1.1 foF2 M(3000)F2 at each (mufval.geo.control_points)
      p1240      Recommendation ITU-R P.1240-2: control points half a hop from each end, F2(dmax)MUF at each
      p1240-all  the same MUF at the middle of every hop, not only the first and the last
    cap: with p1240, a limit in km for the longest hop.
    """
    first, second = PATHS[name]
    sky = Ionosphere(years, tec_file, median_file)
    result = sky.path(first[1:3], second[1:3], muf, cap)
    result["days"] = sky.days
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


def activity(name: str, years, spots_file: Path, directed: bool = False):
    """{(day, hour, band): (testable, heard)} for a path; with directed, a pair of them, one for each
    direction: (stations of the first end heard at the second, stations of the second heard at the first).

    An hour and band is testable when both ends were demonstrably on the air on that band: a station in one
    circle was heard by some skimmer, wherever it is, and a skimmer in the other circle heard some station,
    wherever it is (one way or the other). It is heard when there is a spot between the two circles. Only
    testable hours can say that a band was closed; a silent hour with nobody on the air says nothing.
    """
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
        SELECT s.day, s.utc_hour, s.band,
               bool_or(x.in1) AS tx1, bool_or(x.in2) AS tx2, bool_or(e.in1) AS rx1, bool_or(e.in2) AS rx2,
               bool_or(x.in1 AND e.in2) AS heard12, bool_or(x.in2 AND e.in1) AS heard21
        FROM '{spots_file}' s JOIN cells x ON x.g = s.dx_grid JOIN cells e ON e.g = s.de_grid
        WHERE year(s.day) IN ({", ".join(str(y) for y in years)}) AND (x.in1 OR x.in2 OR e.in1 OR e.in2)
        GROUP BY ALL
    """).fetchall()
    if directed:
        return ({(day, int(hour), band): (bool(tx1 and rx2), bool(h12)) for day, hour, band, tx1, tx2, rx1, rx2, h12, h21 in rows},
                {(day, int(hour), band): (bool(tx2 and rx1), bool(h21)) for day, hour, band, tx1, tx2, rx1, rx2, h12, h21 in rows})
    return {(day, int(hour), band): (bool((tx1 and rx2) or (tx2 and rx1)), bool(h12 or h21))
            for day, hour, band, tx1, tx2, rx1, rx2, h12, h21 in rows}


def auc(score: np.ndarray, outcome: np.ndarray) -> float:
    """How well a score separates the hours heard from the ones not heard: the chance that an hour heard has
    a higher score than one not heard. 0.5 is no better than chance, 1 is a perfect separation."""
    from scipy.stats import rankdata

    positives = int(outcome.sum())
    negatives = outcome.size - positives
    if positives == 0 or negatives == 0:
        return float("nan")
    ranks = rankdata(score)
    return float((ranks[outcome].sum() - positives * (positives + 1) / 2) / (positives * negatives))


def skill(name: str, years, spots_file: Path, median_file: Path = median.TARGET, edge=(0.85, 1.15)):
    """Rows by year and band over the testable hours: how many, the share heard, and for each predictor the
    share of the hours heard it gives as open (hits), the share of those not heard it gives as open (false
    alarms) and the separation (auc). The last columns repeat the separation over the hours on the edge, in
    which the median puts the MUF between edge[0] and edge[1] times the band."""
    predicted = predict(name, years, median_file=median_file)
    row_of = {day: i for i, day in enumerate(predicted["days"])}
    cases = {}
    for (day, hour, band), (testable, heard) in activity(name, years, spots_file).items():
        if not testable or day not in row_of:
            continue
        i = row_of[day]
        margins = []
        for key in ("med", "tec"):
            ways = np.array([predicted[geo.SHORT][key][i, hour], predicted[geo.LONG][key][i, hour]])
            margins.append(np.nan if np.isnan(ways).all() else np.nanmax(ways) / BAND_MHZ[band])
        if not np.isnan(margins).any():
            cases.setdefault((day.year, band), []).append((heard, margins[0], margins[1]))
    rows = []
    for (year, band), some in sorted(cases.items()):
        heard = np.array([c[0] for c in some])
        med, tec = np.array([c[1] for c in some]), np.array([c[2] for c in some])
        row = [year, band, heard.size, float(heard.mean())]
        for score in (med, tec):
            hits = float((score[heard] >= 1).mean()) if heard.any() else np.nan
            alarms = float((score[~heard] >= 1).mean()) if (~heard).any() else np.nan
            row += [hits, alarms, auc(score, heard)]
        near = (med >= edge[0]) & (med <= edge[1])
        row += [int(near.sum()), auc(med[near], heard[near]), auc(tec[near], heard[near])]
        rows.append(row)
    return rows


HIST_STAGES = ((30, 25.0, 0), (45, 40.0, 1), (60, 60.0, 1))     # (days of the year, IG12, hours) either side
HIST_LEAST = 8      # testable hours of other years needed to trust a stage


def history_score(cases: dict, ig12: dict, target_years=None, stages=HIST_STAGES, least: int = HIST_LEAST) -> dict:
    """{(day, hour, band): score} for every testable hour of cases (of target_years only, when given), from
    what was heard in OTHER years.

    The score of an hour is the share of the testable hours of other years, on the same band and path, at the
    same UTC hour, at a near time of the year and with a near solar index IG12, in which the path was heard.
    The year of the hour itself is never used. When too few hours match, the windows are widened; if even the
    widest has too few, the score is the share heard over all the other years on that band.
    cases: {(day, hour, band): (testable, heard)}; ig12: {(year, month): value}.
    """
    scores = {}
    for band in sorted({key[2] for key in cases}):
        keys = [key for key, (testable, _) in cases.items() if testable and key[2] == band and (key[0].year, key[0].month) in ig12]
        if not keys:
            continue
        year = np.array([k[0].year for k in keys])
        doy = np.array([k[0].timetuple().tm_yday for k in keys])
        hour = np.array([k[1] for k in keys])
        index = np.array([ig12[(k[0].year, k[0].month)] for k in keys])
        heard = np.array([cases[k][1] for k in keys])
        for y in np.unique(year):
            if target_years is not None and y not in target_years:
                continue
            others = year != y
            base = float(heard[others].mean()) if others.any() else float("nan")
            for i in np.flatnonzero(year == y):
                apart = np.abs(doy - doy[i])
                apart = np.minimum(apart, 365 - apart)
                clock = np.abs(hour - hour[i])
                clock = np.minimum(clock, 24 - clock)
                score = base
                for days, solar, hours in stages:
                    near = others & (apart <= days) & (np.abs(index - index[i]) <= solar) & (clock <= hours)
                    if near.sum() >= least:
                        score = float(heard[near].mean())
                        break
                scores[keys[i]] = score
    return scores


def observed(name: str, years, spots_file: Path, ig12: dict, all_years) -> list:
    """[(label of the direction, cases, history)] of a path: what was testable and heard in every year, and
    the number the history of other years gives each testable hour of `years`. Each direction has its own
    history: the stations, the receivers and the hours of activity of one are not those of the other. None of
    this depends on how the MUF is worked out."""
    first, second = PATHS[name]
    one, two = activity(name, all_years, spots_file, directed=True)
    return [(label, cases, history_score(cases, ig12, target_years=set(years)))
            for label, cases in ((f"stations of {first[0]} heard at {second[0]}", one),
                                 (f"stations of {second[0]} heard at {first[0]}", two))]


def scored_cases(name: str, years, spots_file: Path, ig12: dict, all_years, median_file: Path = median.TARGET,
                 muf: str = "simple", cap=None, seen: list = None) -> list:
    """[(label of the direction, {(year, band): [(day, heard, median, tec, history, history with tec, hour)]})]:
    every testable hour of `years` with the number each predictor gives it, for each direction of a path.
    seen: what observed() gave for this path, to save working it out again."""
    predicted = predict(name, years, median_file=median_file, muf=muf, cap=cap)
    row_of = {day: i for i, day in enumerate(predicted["days"])}
    result = []
    for label, cases, hist in (seen if seen is not None else observed(name, years, spots_file, ig12, all_years)):
        grouped = {}
        for key, (testable, heard) in cases.items():
            day, hour, band = key
            if not testable or day not in row_of or key not in hist or np.isnan(hist[key]):
                continue
            i = row_of[day]
            margins = []
            for kind in ("med", "tec"):
                ways = np.array([predicted[geo.SHORT][kind][i, hour], predicted[geo.LONG][kind][i, hour]])
                margins.append(np.nan if np.isnan(ways).all() else np.nanmax(ways) / BAND_MHZ[band])
            if np.isnan(margins).any():
                continue
            med, tec = margins
            both = hist[key] * float(np.clip(tec / med, 0.5, 2.0))    # the history, moved by what TEC says of the day
            grouped.setdefault((day.year, band), []).append((day, heard, med, tec, hist[key], both, hour))
        result.append((label, grouped))
    return result


def skill_with_history(name: str, years, spots_file: Path, ig12: dict, all_years, median_file: Path = median.TARGET,
                       edge=(0.85, 1.15)):
    """[(label of the direction, rows)]: rows by year and band over the testable hours of `years`: how many,
    the share heard, and the separation (auc) of the median, of the median with TEC, of the history of other
    years, and of the history and TEC together; then the same four over the hours on the edge."""
    result = []
    for label, grouped in scored_cases(name, years, spots_file, ig12, all_years, median_file):
        rows = []
        for (year, band), some in sorted(grouped.items()):
            heard = np.array([c[1] for c in some])
            scores = [np.array([c[k] for c in some]) for k in (2, 3, 4, 5)]
            near = (scores[0] >= edge[0]) & (scores[0] <= edge[1])
            rows.append([year, band, heard.size, float(heard.mean())]
                        + [auc(score, heard) for score in scores]
                        + [int(near.sum())] + [auc(score[near], heard[near]) for score in scores])
        result.append((label, rows))
    return result
