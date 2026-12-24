"""The TEC maps as numbers: one global map for each UTC hour of each day, and the median of the days before.

The IONEX files of mufval.tec hold a map every 15 minutes on a grid of 2.5 degrees of latitude by 5 of
longitude. Here the four maps of each hour are averaged (the spots are counted by the hour too) and everything
is kept in one file of arrays, out/tec-hourly.npz:

    days   the dates, in order (numpy datetime64[D])
    lat    87.5 ... -87.5         lon   -180 ... 180
    tec    [day, hour, lat, lon] in TEC units; NaN where the map has no value

The reference for a day is the median, cell by cell and hour by hour, of the 15 days before it (median_before).
"""

import datetime as dt
import re
import subprocess
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from . import paths, tec

TARGET = paths.OUT / "tec-hourly.npz"
MISSING = 9999
WINDOW = 15
# a cell with no value in any of the maps averaged stays NaN; numpy's warning about it says nothing new
warnings.filterwarnings("ignore", message="Mean of empty slice")
warnings.filterwarnings("ignore", message="All-NaN slice encountered")
_DATA = re.compile(r"[\s\d-]+")     # a line of values; the other lines of a map carry a label in letters


def read_ionex(path: Path):
    """(lat, lon, maps[n, lat, lon] in TEC units with NaN for no value, seconds between maps, epochs[n] of the
    maps) of an IONEX file, compressed (.Z or .gz) or not. Only the TEC maps are read, not the RMS maps that
    follow them."""
    path = Path(path)
    if path.suffix in (".Z", ".gz"):
        text = subprocess.run(["gzip", "-dc", str(path)], check=True, capture_output=True).stdout.decode("ascii", "replace")
    else:
        text = path.read_text("ascii", "replace")
    head, _, body = text.partition("END OF HEADER")
    found = {}
    for line in head.splitlines():
        label = line[60:].strip()
        if label in ("LAT1 / LAT2 / DLAT", "LON1 / LON2 / DLON"):
            found[label[:3]] = [float(v) for v in line[:60].split()]
        elif label in ("EXPONENT", "INTERVAL"):
            found[label] = int(line[:60].split()[0])
    lat1, lat2, dlat = found["LAT"]
    lon1, lon2, dlon = found["LON"]
    lat = np.arange(round((lat2 - lat1) / dlat) + 1) * dlat + lat1
    lon = np.arange(round((lon2 - lon1) / dlon) + 1) * dlon + lon1
    scale = 10.0 ** found.get("EXPONENT", -1)
    maps = []
    epochs = []
    for block in body.split("START OF TEC MAP")[1:]:
        block = block.split("END OF TEC MAP")[0]
        lines = block.splitlines()[:-1]      # the last one is the start of the "END OF TEC MAP" line: its number
        epoch = next((line[:36].split() for line in lines if line[60:].strip() == "EPOCH OF CURRENT MAP"), None)
        if epoch is None:
            raise ValueError(f"{path.name}: a TEC map without EPOCH OF CURRENT MAP")
        year, month, day, hour, minute, second = (int(v) for v in epoch)
        epochs.append(dt.datetime(year, month, day) + dt.timedelta(hours=hour, minutes=minute, seconds=second))
        numbers = " ".join(line for line in lines if _DATA.fullmatch(line))
        values = np.array(numbers.split(), dtype=np.float32)
        if values.size != lat.size * lon.size:
            raise ValueError(f"{path.name}: a map with {values.size} values, {lat.size * lon.size} expected")
        values[values == MISSING] = np.nan
        maps.append(values.reshape(lat.size, lon.size) * scale)
    return lat, lon, np.stack(maps), found.get("INTERVAL", 900), np.array(epochs, dtype="datetime64[s]")


def hourly(maps: np.ndarray, epochs: np.ndarray, day) -> np.ndarray:
    """[24, lat, lon]: the mean of the maps of each hour of the day. Each map is put in its hour by the epoch
    the file declares for it; a map of another day is not used, and an hour with no map is empty. Raises when
    no map is of the day."""
    dates = epochs.astype("datetime64[D]")
    on_day = dates == np.datetime64(day)
    if not on_day.any():
        raise ValueError(f"no map of {day}")
    hours = ((epochs - dates).astype("timedelta64[h]")).astype(int)
    out = np.full((24,) + maps.shape[1:], np.nan, dtype=np.float32)
    for h in range(24):
        pick = on_day & (hours == h)
        if pick.any():
            with np.errstate(invalid="ignore"):
                out[h] = np.nanmean(maps[pick], axis=0).astype(np.float32)
    return out


def _one(day, path):
    lat, lon, maps, interval, epochs = read_ionex(path)
    return lat, lon, hourly(maps, epochs, day)


def build(days, product: str = "uqrg", folder: Path = None, target: Path = None, workers: int = 4, report=None) -> dict:
    """Read the files of the days that are there and write target. Returns what was done."""
    folder = folder or tec.PRODUCTS[product]["folder"]
    target = target or TARGET
    have = [day for day in days if tec.file_of(day, product, folder).is_file()]
    if not have:
        raise SystemExit(f"no TEC files under {folder}: python -m mufval.cli tec-fetch")
    grids, bad = {}, []
    with ProcessPoolExecutor(max_workers=max(1, workers)) as pool:
        for done, (day, result) in enumerate(zip(have, _safe(pool, [(d, tec.file_of(d, product, folder)) for d in have])), 1):
            if isinstance(result, Exception):
                bad.append((day, str(result)))
            else:
                grids[day] = result
            if report and done % 50 == 0:
                report(done, len(have))
    kept = sorted(grids)
    lat, lon, _ = grids[kept[0]]
    cube = np.stack([grids[day][2] for day in kept])
    target.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(target, days=np.array(kept, dtype="datetime64[D]"), lat=lat, lon=lon, tec=cube)
    return {"days": len(kept), "wanted": len(days), "bad": bad, "shape": cube.shape,
            "missing_cells": float(np.isnan(cube).mean())}


def _safe(pool, items):
    futures = [pool.submit(_one, day, path) for day, path in items]
    for future in futures:
        try:
            yield future.result()
        except Exception as error:   # one unreadable file does not stop the run; it is reported
            yield error


class Grid:
    """The table of out/tec-hourly.npz, with the median of the days before."""

    def __init__(self, path: Path = TARGET):
        data = np.load(path)
        self.days, self.lat, self.lon, self.tec = data["days"], data["lat"], data["lon"], data["tec"]
        self._index = {day: i for i, day in enumerate(self.days.astype(object))}

    def day(self, date: dt.date) -> np.ndarray:
        """[hour, lat, lon] of a date."""
        return self.tec[self._index[date]]

    def median_before(self, date: dt.date, window: int = WINDOW, least: int = 10) -> np.ndarray:
        """[hour, lat, lon]: the median of the `window` days before the date (the date itself not included).
        Raises LookupError when fewer than `least` of those days are in the table."""
        rows = [self._index[d] for d in (date - dt.timedelta(days=k) for k in range(1, window + 1)) if d in self._index]
        if len(rows) < least:
            raise LookupError(f"{len(rows)} of the {window} days before {date} are in the table")
        with np.errstate(invalid="ignore"):
            return np.nanmedian(self.tec[rows], axis=0)

    def ratio(self, date: dt.date, window: int = WINDOW) -> np.ndarray:
        """[hour, lat, lon]: TEC of the date over the median of the days before."""
        with np.errstate(invalid="ignore", divide="ignore"):
            return self.day(date) / self.median_before(date, window)


def global_mean(grid: np.ndarray, lat: np.ndarray, weighted: bool = False) -> float:
    """Mean of a [lat, lon] map over the grid, or weighted by the area of each cell."""
    if not weighted:
        return float(np.nanmean(grid))
    weight = np.cos(np.radians(lat))[:, None] * np.ones_like(grid)
    ok = ~np.isnan(grid)
    return float((grid[ok] * weight[ok]).sum() / weight[ok].sum())


def check_storm(folder: Path = tec.FOLDER, date=dt.date(2024, 5, 11), hours=(0, 12), window: int = WINDOW):
    """The global mean TEC of the map of each hour and of the median of the days before, read straight from
    the files (the maps of the hour itself, not hourly means), to set beside published figures.
    Returns [(hour, median, instant, median weighted, instant weighted)] or None if files are not there."""
    files = [tec.file_of(date - dt.timedelta(days=k), "uqrg", folder) for k in range(window + 1)]
    if not all(f.is_file() for f in files):
        return None
    lat, _, today, interval, _ = read_ionex(files[0])
    before = [read_ionex(f)[2] for f in files[1:]]
    rows = []
    for hour in hours:
        i = hour * 3600 // interval
        median = np.nanmedian(np.stack([maps[i] for maps in before]), axis=0)
        rows.append((hour, global_mean(median, lat), global_mean(today[i], lat),
                     global_mean(median, lat, True), global_mean(today[i], lat, True)))
    return rows


YEARLY = paths.OUT / "tec-hourly"


def yearly_folder(product: str = "uqrg") -> Path:
    """The folder of the per-year tables of a product (out/tec-hourly for the rapid one)."""
    return YEARLY if product == "uqrg" else paths.OUT / f"tec-hourly-{product}"


def build_year(year: int, product: str = "uqrg", folder: Path = None, target_folder: Path = None, workers: int = 4) -> dict:
    """Write target_folder/<year>.npz: the same arrays as build(), for every day of the year in order, with
    NaN for the days whose file is not there. Returns {"days": read, "of": in the year, "bad": [...]}."""
    folder = folder or tec.PRODUCTS[product]["folder"]
    target_folder = target_folder or yearly_folder(product)
    first = dt.date(year, 1, 1)
    every = [first + dt.timedelta(days=k) for k in range((dt.date(year + 1, 1, 1) - first).days)]
    have = [day for day in every if tec.file_of(day, product, folder).is_file()]
    if not have:
        return {"days": 0, "of": len(every), "bad": []}
    grids, bad = {}, []
    with ProcessPoolExecutor(max_workers=max(1, workers)) as pool:
        for day, result in zip(have, _safe(pool, [(d, tec.file_of(d, product, folder)) for d in have])):
            if isinstance(result, Exception):
                bad.append((day, str(result)))
            else:
                grids[day] = result
    if not grids:
        return {"days": 0, "of": len(every), "bad": bad}
    lat, lon, sample = next(iter(grids.values()))
    cube = np.full((len(every),) + sample.shape, np.nan, dtype=np.float32)
    for i, day in enumerate(every):
        if day in grids:
            cube[i] = grids[day][2]
    target_folder.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(target_folder / f"{year}.npz", days=np.array(every, dtype="datetime64[D]"), lat=lat, lon=lon, tec=cube)
    return {"days": len(grids), "of": len(every), "bad": bad}


def load_year(year: int, folder: Path = YEARLY, before: int = WINDOW):
    """(days, lat, lon, tec) for the year, with the last `before` days of the year before in front when that
    year is there (NaN otherwise), so that the median of the days before exists from the first of January."""
    data = np.load(folder / f"{year}.npz")
    days, lat, lon, cube = data["days"], data["lat"], data["lon"], data["tec"]
    front_days = days[0] - np.arange(before, 0, -1).astype("timedelta64[D]")
    front = np.full((before,) + cube.shape[1:], np.nan, dtype=np.float32)
    earlier = folder / f"{year - 1}.npz"
    if earlier.is_file():
        front = np.load(earlier)["tec"][-before:]
    return np.concatenate([front_days, days]), lat, lon, np.concatenate([front, cube])
