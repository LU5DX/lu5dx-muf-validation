"""Day by day at the ionosondes: the foF2 measured each hour against the monthly median and against the
median corrected with TEC.

For a station and a month, with foF2 measured (one value an hour and day, the median of its soundings):

    map        the monthly median of the CCIR maps at the station (mufval.median)
    map+TEC    that median times the square root of TEC over the median TEC of the 15 days before, at the
               station (the method of Gulyaeva et al., 2026)
    own        the median of the station's own measurements of the month, hour by hour: the best that a value
               fixed for the month can do, and free of any bias of the maps
    own+TEC    that one with the same TEC correction: what TEC says about the day, with nothing else in the way

The error of each is the root mean square of predicted minus measured, in MHz, over the hours with both.
"""

import datetime as dt

import numpy as np

from . import geo, giro, median, pilot


def daily_hourly(times: np.ndarray, values: np.ndarray) -> dict:
    """{date: foF2[24] with NaN where there is no sounding}, the median of the soundings of each hour."""
    days = times.astype("datetime64[D]")
    hours = (times.astype("datetime64[h]") - days).astype(int)
    table = {}
    for day in np.unique(days):
        row = np.full(24, np.nan, dtype=np.float32)
        on_day = days == day
        for hour in np.unique(hours[on_day]):
            row[hour] = np.median(values[on_day & (hours == hour)])
        table[day.astype(object)] = row
    return table


def rms(predicted: np.ndarray, measured: np.ndarray) -> float:
    return float(np.sqrt(np.mean((predicted - measured) ** 2)))


def compare(code: str, year: int, month: int, tec: dict, ratio_cache: dict, ig12: float, least_days: int = 10):
    """A dict with the station, the number of hours compared and the errors, or None when there is no data."""
    path = giro.file_of(code, year, month)
    if not path.is_file():
        return None
    station, times, values = giro.read(path)
    if station is None or values.size == 0:
        return None
    measured = daily_hourly(times, values)
    if code not in ratio_cache:      # TEC over its median of the days before, at the station, for every day
        series = geo.sample(tec["tec"], tec["lat"], tec["lon"], station["lat"], station["lon"])
        ratio_cache[code] = pilot.rolling_ratio(tec["days"], series)
    row_of = {day: i for i, day in enumerate(tec["days"].astype(object))}
    days = [day for day in sorted(measured) if day in row_of]
    if len(days) < least_days:
        return None
    obs = np.stack([measured[day] for day in days])
    factor = np.sqrt(np.stack([ratio_cache[code][row_of[day]] for day in days]))
    with np.errstate(invalid="ignore"):
        own = np.where((~np.isnan(obs)).sum(axis=0) >= least_days, np.nanmedian(obs, axis=0), np.nan)
    lat, lon = np.array([station["lat"]]), np.array([station["lon"]])
    of_map = median.maps(year, month, ig12, lat, lon)[0][:, 0, 0]
    ok = ~np.isnan(obs) & ~np.isnan(factor) & ~np.isnan(own)[None, :]
    if ok.sum() < 24 * least_days // 2:
        return None
    grid_map, grid_own = np.broadcast_to(of_map, obs.shape), np.broadcast_to(own, obs.shape)
    relative = obs[ok] / grid_own[ok]
    return {
        "station": station, "hours": int(ok.sum()), "days": len(days),
        "map": rms(grid_map[ok], obs[ok]), "map_tec": rms((grid_map * factor)[ok], obs[ok]),
        "own": rms(grid_own[ok], obs[ok]), "own_tec": rms((grid_own * factor)[ok], obs[ok]),
        # how much of the day-to-day change of foF2 the TEC correction follows
        "corr": float(np.corrcoef(relative, factor[ok])[0, 1]) if relative.std() > 0 and factor[ok].std() > 0 else np.nan,
        "spread": float(relative.std()),
    }


def station_month(code: str, year: int, month: int, tec: dict, ratio_cache: dict, ig12: float, least_days: int = 10):
    """What compare() works with, kept apart: a dict with the station, its days, foF2 measured [day, 24], the
    TEC factor [day, 24], the station's own median [24] and the median of the maps [24]; None without data."""
    path = giro.file_of(code, year, month)
    if not path.is_file():
        return None
    station, times, values = giro.read(path)
    if station is None or values.size == 0:
        return None
    measured = daily_hourly(times, values)
    if code not in ratio_cache:
        series = geo.sample(tec["tec"], tec["lat"], tec["lon"], station["lat"], station["lon"])
        ratio_cache[code] = pilot.rolling_ratio(tec["days"], series)
    row_of = {day: i for i, day in enumerate(tec["days"].astype(object))}
    days = [day for day in sorted(measured) if day in row_of]
    if len(days) < least_days:
        return None
    obs = np.stack([measured[day] for day in days])
    with np.errstate(invalid="ignore"):
        factor = np.sqrt(np.stack([ratio_cache[code][row_of[day]] for day in days]))
        own = np.where((~np.isnan(obs)).sum(axis=0) >= least_days, np.nanmedian(obs, axis=0), np.nan)
    lat, lon = np.array([station["lat"]]), np.array([station["lon"]])
    of_map = median.maps(year, month, ig12, lat, lon)[0][:, 0, 0]
    return {"station": station, "days": days, "obs": obs, "factor": factor, "own": own, "map": of_map}


def transfer(here: dict, there: dict, least: int = 120):
    """foF2 at one ionosonde (here) predicted from what another (there) measured in the same UTC hour, against
    the TEC correction at the first. Both are station_month() of the same month.

    What the other station measured is carried over as a ratio: its foF2 of the hour over its median, times
    the median at the first station. Two medians are tried, as in compare(): that of the maps at each station,
    and each station's own of the month. Returns a dict with the distance in km, the hours compared and the
    root mean square errors, in MHz, over the hours in which every prediction has a value; None with fewer
    than `least` such hours.
    """
    row_there = {day: i for i, day in enumerate(there["days"])}
    common = [(i, row_there[day]) for i, day in enumerate(here["days"]) if day in row_there]
    if not common:
        return None
    i, j = (np.array(v) for v in zip(*common))
    obs, factor, other = here["obs"][i], here["factor"][i], there["obs"][j]
    grid_map, grid_own = np.broadcast_to(here["map"], obs.shape), np.broadcast_to(here["own"], obs.shape)
    with np.errstate(invalid="ignore", divide="ignore"):
        by_map = grid_map * other / np.broadcast_to(there["map"], other.shape)
        by_own = grid_own * other / np.broadcast_to(there["own"], other.shape)
    ok = ~np.isnan(obs) & ~np.isnan(factor) & ~np.isnan(by_map) & ~np.isnan(by_own) & ~np.isnan(grid_own)
    if ok.sum() < least:
        return None
    a, b = here["station"], there["station"]
    return {"km": geo.distance(a["lat"], a["lon"], b["lat"], b["lon"]), "hours": int(ok.sum()),
            "map": rms(grid_map[ok], obs[ok]), "map_tec": rms((grid_map * factor)[ok], obs[ok]), "map_sonde": rms(by_map[ok], obs[ok]),
            "own": rms(grid_own[ok], obs[ok]), "own_tec": rms((grid_own * factor)[ok], obs[ok]), "own_sonde": rms(by_own[ok], obs[ok])}


def catalog(years, month: int = 3, least: int = 500, folder=None) -> list:
    """The ionosondes with a kept answer for `month` of some of the years: [(code, name, lat, lon, {year: foF2
    values})], only those with at least `least` values in one of the years. Places as the database gives them."""
    folder = folder or giro.FOLDER
    rows = []
    for path in sorted(folder.glob("*")):
        if not path.is_dir():
            continue
        station, counts = None, {}
        for year in years:
            file = giro.file_of(path.name, year, month, folder)
            if file.is_file():
                got, _, values = giro.read(file)
                if got is not None:
                    station = got
                    counts[year] = int(values.size)
        if station is not None and max(counts.values(), default=0) >= least:
            rows.append((path.name, station["name"], station["lat"], station["lon"], counts))
    return rows


def cover(pairs: list, stations: list, year: int, hop: float = 3000.0, least: int = 500) -> list:
    """For each pair (beacon, de_grid, (lat, lon) of the beacon, hours heard): the hops of the short path with
    hops of `hop` km at most, the points of reflection that matter (the middle for one hop, the first and the
    last for more) and, for each, the nearest ionosonde with data in the year and its distance.

    Returns [(beacon, de_grid, km, hops, heard, [(distance, code), ...])].
    """
    have = [(code, lat, lon) for code, _, lat, lon, counts in stations if counts.get(year, 0) >= least]
    result = []
    for beacon, grid, a, heard in pairs:
        b = geo.grid_centre(grid)
        length, point = geo.along(a, b, geo.SHORT)
        hops = max(1, int(np.ceil(length / hop)))
        each = length / hops
        places = [length / 2] if hops == 1 else [each / 2, length - each / 2]
        nearest = []
        for km in places:
            lat, lon = point(km)
            nearest.append(min(((geo.distance(lat, lon, la, lo), code) for code, la, lo in have), default=(float("inf"), None)))
        result.append((beacon, grid, length, hops, heard, nearest))
    return result
