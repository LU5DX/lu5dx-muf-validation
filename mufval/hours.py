"""The conditions of each UTC hour: Sun, solar wind, geomagnetic field and calendar.

One row an hour in out/data/hours.parquet, to be joined to anything by day and hour. Sources, each kept as
downloaded under out/data/indices/:

    OMNI 2, hourly, extended files (NASA/GSFC Space Physics Data Facility),
        https://spdf.gsfc.nasa.gov/pub/data/omni/low_res_omni/extended/omni2_<year>.dat
        interplanetary field, solar wind, Dst, AE, PC(N), proton fluxes, Lyman alpha, and Kp, ap, F10.7, R
    Hp60 and ap60, hourly geomagnetic indices (GFZ Potsdam, CC BY 4.0; Matzka et al., 2024,
        https://doi.org/10.5880/Hpo.0003), https://kp.gfz.de/app/files/Hp60_ap60_complete_series.txt
    X-ray irradiance, 1-minute averages, science quality (NOAA NCEI), GOES-15, -16 and -18,
        https://www.ncei.noaa.gov/data/goes-space-environment-monitor/access/science/xrs/goes<nn>/xrsf-l2-avg1m_science/
        (to GOES-15) and
        https://data.ngdc.noaa.gov/platforms/solar-space-observing-satellites/goes/goes<nn>/l2/data/xrsf-l2-avg1m_science/
    the indices file of IRI for IG12 and Rz12 (out/ig_rz.dat)

Columns (NaN where the source has no value):

    day, utc_hour
    bz, bt (nT, GSM), sw_speed (km/s), sw_density (cm-3), sw_pressure (nPa)       solar wind at the Earth
    dst, ae, pcn (nT; PC(N) unitless), kp (0 to 9), ap, hp60, ap60                 geomagnetic field
    protons10, protons30, protons60 (cm-2 s-1 sr-1, above 10, 30 and 60 MeV)
    xray_mean, xray_max (W/m2, 0.1 to 0.8 nm), xray_short_max (0.05 to 0.4 nm)    of the hour
    f107, sunspots (of the day), lyman_alpha (W/m2), ig12, rz12 (of the month)
    and what came before, for the ionosphere answers late:
    xray_max_3h, _6h, _24h    highest X-ray irradiance in the hours before, this one not counted
    bz_min_3h, _6h, _24h      lowest Bz
    hp60_max_3h, _6h, _24h    highest Hp60
    ap60_mean_24h, _72h       mean ap60
    dst_min_24h               lowest Dst
    hours_since_storm         hours since Hp60 was last 5 or more (NaN before the first)
    weekday (0 Monday to 6 Sunday), weekend, contest (names, separated by +), contest_modes, contest_bands
"""

import datetime as dt
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

from . import contests, paths

FOLDER = paths.OUT / "data" / "indices"
TARGET = paths.OUT / "data" / "hours.parquet"
AGENT = "mufval (amateur radio propagation study; LU5DX)"
OMNI = "https://spdf.gsfc.nasa.gov/pub/data/omni/low_res_omni/extended/omni2_{year}.dat"
HPO = "https://kp.gfz.de/app/files/Hp60_ap60_complete_series.txt"
XRS = "https://data.ngdc.noaa.gov/platforms/solar-space-observing-satellites/goes/goes{sat}/l2/data/xrsf-l2-avg1m_science/"
XRS_OLD = "https://www.ncei.noaa.gov/data/goes-space-environment-monitor/access/science/xrs/goes{sat}/xrsf-l2-avg1m_science/"


def xrs_folder(sat: int) -> str:
    """Where the 1-minute averages of a satellite are: GOES-13 to -15 on one server, GOES-16 on on another."""
    return (XRS_OLD if sat <= 15 else XRS).format(sat=sat)
# satellites to take the X-rays of a year from, the first that has it first
XRS_SATELLITES = {**{year: (15, 14, 13) for year in range(2010, 2017)}, **{year: (16, 15) for year in range(2017, 2020)},
                  **{year: (16,) for year in range(2020, 2022)}, 2022: (16, 18), **{year: (18, 16) for year in range(2023, 2031)}}

# word of the OMNI record (from 1): (column, value that means missing)
OMNI_WORDS = {"bt": (9, 999.9), "bz": (17, 999.9), "sw_density": (24, 999.9), "sw_speed": (25, 9999.0),
              "sw_pressure": (29, 99.99), "kp10": (39, 99), "sunspots": (40, 999), "dst": (41, 99999), "ae": (42, 9999),
              "protons10": (46, 99999.99), "protons30": (47, 99999.99), "protons60": (48, 99999.99), "ap": (50, 999),
              "f107": (51, 999.9), "pcn": (52, 999.9), "lyman_alpha": (56, 0.999999)}


def get(url: str, target: Path, waits=(2, 10, 30), timeout=120) -> str:
    """Download url to target unless it is there; returns "kept", "new" or the problem."""
    if target.is_file() and target.stat().st_size > 0:
        return "kept"
    target.parent.mkdir(parents=True, exist_ok=True)
    problem = ""
    for wait in (*waits, None):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(request, timeout=timeout) as answer:
                part = target.with_suffix(target.suffix + ".part")
                with part.open("wb") as handle:
                    while True:
                        block = answer.read(1 << 20)
                        if not block:
                            break
                        handle.write(block)
                part.replace(target)
                return "new"
        except (urllib.error.URLError, OSError) as error:
            problem = f"{type(error).__name__}: {error}"
            if isinstance(error, urllib.error.HTTPError) and error.code == 404:
                break
        if wait is not None:
            time.sleep(wait)
    return problem


def listing(url: str, timeout=60) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as answer:
        return answer.read().decode("utf-8", "replace")


def fetch(years, folder: Path = FOLDER, report=print) -> None:
    """Download what build() reads. A file already there is kept."""
    for year in years:
        report(f"OMNI {year}: " + get(OMNI.format(year=year), folder / f"omni2_{year}.dat"))
    report("Hp60: " + get(HPO, folder / "Hp60_ap60_complete_series.txt"))
    pages = {}
    for year in years:
        for sat in XRS_SATELLITES.get(year, ()):
            if any(folder.glob(f"sci_xrsf-l2-avg1m_g{sat}_y{year}_*.nc")):
                report(f"X-rays {year} GOES-{sat}: kept")
                continue
            try:
                if sat not in pages:
                    pages[sat] = listing(xrs_folder(sat))
            except (urllib.error.URLError, OSError) as error:
                pages[sat] = ""
                report(f"X-rays GOES-{sat}: no listing ({error})")
            names = re.findall(rf"sci_xrsf-l2-avg1m_g{sat}_y{year}_v[\d-]+\.nc", pages[sat])
            if not names:
                report(f"X-rays {year} GOES-{sat}: not in the listing")
                continue
            report(f"X-rays {year} GOES-{sat}: " + get(xrs_folder(sat) + sorted(names)[-1], folder / sorted(names)[-1]))


def read_omni(path: Path) -> dict:
    """{name: [hours of the year]} and "time" (datetime64[h]) from an OMNI 2 file of a year."""
    rows = [line.split() for line in Path(path).read_text("ascii", "replace").splitlines() if line.strip()]
    rows = [row for row in rows if len(row) >= 55]
    year, doy, hour = (np.array([int(row[k]) for row in rows]) for k in range(3))
    when = (np.array([f"{y}-01-01" for y in year], dtype="datetime64[D]") + (doy - 1)).astype("datetime64[h]") + hour
    result = {"time": when}
    for name, (word, fill) in OMNI_WORDS.items():
        values = np.array([float(row[word - 1]) if len(row) >= word else np.nan for row in rows])
        values[np.isclose(values, fill) | (values >= fill)] = np.nan
        result[name] = values
    return result


def read_hpo(path: Path) -> dict:
    """{"time", "hp60", "ap60"} from the complete series of GFZ."""
    when, hp, ap = [], [], []
    for line in Path(path).read_text("ascii", "replace").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        p = line.split()
        when.append(np.datetime64(f"{int(p[0]):04d}-{int(p[1]):02d}-{int(p[2]):02d}", "h") + int(float(p[3])))
        hp.append(float(p[7]))
        ap.append(float(p[8]))
    hp, ap = np.array(hp), np.array(ap)
    hp[hp < 0], ap[ap < 0] = np.nan, np.nan
    return {"time": np.array(when, dtype="datetime64[h]"), "hp60": hp, "ap60": ap}


def read_xrs(path: Path) -> dict:
    """{"time" (hours), "xray_mean", "xray_max", "xray_short_max"} from a file of 1-minute averages: the mean
    and the highest of each hour, over the minutes whose flag is good."""
    import netCDF4

    with netCDF4.Dataset(path) as data:
        data.set_auto_mask(False)
        units = data.variables["time"].units          # "seconds since 2000-01-01 12:00:00"
        origin = np.datetime64(units.split("since")[1].strip().replace(" UTC", "").replace(" ", "T"), "s")
        when = origin + data.variables["time"][:].astype("int64").astype("timedelta64[s]")

        def flux(prefix):
            name = next(n for n in (f"{prefix}_flux", f"{prefix.upper()}_flux", f"{prefix}_FLUX") if n in data.variables)
            values = np.array(data.variables[name][:], dtype=float)
            fill = getattr(data.variables[name], "_FillValue", -9999.0)
            values[(values == fill) | (values <= 0) | ~np.isfinite(values)] = np.nan
            flag = next((n for n in (f"{prefix}_flag", f"{prefix}_flags") if n in data.variables), None)
            if flag is not None:
                values[np.array(data.variables[flag][:]) != 0] = np.nan
            return values

        long_band, short_band = flux("xrsb"), flux("xrsa")
    hour = when.astype("datetime64[h]")
    hours, where = np.unique(hour, return_inverse=True)
    out = {"time": hours}
    for name, values, how in (("xray_mean", long_band, "mean"), ("xray_max", long_band, "max"), ("xray_short_max", short_band, "max")):
        result = np.full(hours.size, np.nan)
        ok = ~np.isnan(values)
        if how == "mean":
            total = np.bincount(where[ok], weights=values[ok], minlength=hours.size)
            count = np.bincount(where[ok], minlength=hours.size)
            result[count > 0] = total[count > 0] / count[count > 0]
        else:
            np.fmax.at(result, where[ok], values[ok])
        out[name] = result
    return out


def before(values: np.ndarray, hours: int, how) -> np.ndarray:
    """For each hour, `how` (np.nanmax, np.nanmin or np.nanmean) over the `hours` hours before it."""
    import warnings

    padded = np.concatenate([np.full(hours, np.nan), values])
    windows = np.lib.stride_tricks.sliding_window_view(padded, hours)[:values.size]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return how(windows, axis=1)


def build(years, indices: Path, folder: Path = FOLDER, target: Path = TARGET, report=print) -> dict:
    """Write the table of hours for the years given; returns {column: share of the hours with a value}."""
    import duckdb

    from . import solar

    start = np.datetime64(f"{min(years)}-01-01T00", "h")
    stop = np.datetime64(f"{max(years) + 1}-01-01T00", "h")
    when = np.arange(start, stop)
    n = when.size
    row = lambda t: (t - start).astype(int)                                             # noqa: E731
    table = {}

    def put(name, times, values):
        column = table.setdefault(name, np.full(n, np.nan))
        at = row(times)
        ok = (at >= 0) & (at < n) & ~np.isnan(values)
        fresh = ok.copy()
        fresh[ok] = np.isnan(column[at[ok]])          # a source read earlier is not overwritten
        column[at[fresh]] = values[fresh]

    for year in years:
        path = folder / f"omni2_{year}.dat"
        if path.is_file():
            got = read_omni(path)
            for name in OMNI_WORDS:
                put(name, got["time"], got[name])
    for name in OMNI_WORDS:
        table.setdefault(name, np.full(n, np.nan))
    table["kp"] = table.pop("kp10") / 10.0
    path = folder / "Hp60_ap60_complete_series.txt"
    got = read_hpo(path) if path.is_file() else {"time": when[:0], "hp60": np.array([]), "ap60": np.array([])}
    for name in ("hp60", "ap60"):
        put(name, got["time"], got[name])
    for name in ("xray_mean", "xray_max", "xray_short_max"):
        table[name] = np.full(n, np.nan)
    for year in years:
        for sat in XRS_SATELLITES.get(year, ()):
            for path in sorted(folder.glob(f"sci_xrsf-l2-avg1m_g{sat}_y{year}_*.nc"))[-1:]:
                try:
                    got = read_xrs(path)
                except Exception as error:      # a file of another layout must not stop the rest
                    report(f"{path.name}: not read ({type(error).__name__}: {error})")
                    continue
                for name in ("xray_mean", "xray_max", "xray_short_max"):
                    put(name, got["time"], got[name])
    monthly = solar.read_ig_rz(indices) if Path(indices).is_file() else {}
    days = when.astype("datetime64[D]")
    dates = days.astype(object)
    table["ig12"] = np.array([monthly.get((d.year, d.month), (np.nan, np.nan))[0] for d in dates])
    table["rz12"] = np.array([monthly.get((d.year, d.month), (np.nan, np.nan))[1] for d in dates])
    for hours in (3, 6, 24):
        table[f"xray_max_{hours}h"] = before(table["xray_max"], hours, np.nanmax)
        table[f"bz_min_{hours}h"] = before(table["bz"], hours, np.nanmin)
        table[f"hp60_max_{hours}h"] = before(table["hp60"], hours, np.nanmax)
    table["ap60_mean_24h"] = before(table["ap60"], 24, np.nanmean)
    table["ap60_mean_72h"] = before(table["ap60"], 72, np.nanmean)
    table["dst_min_24h"] = before(table["dst"], 24, np.nanmin)
    since, last = np.full(n, np.nan), None
    for i, value in enumerate(table["hp60"]):
        if last is not None:
            since[i] = i - last
        if value >= 5:
            last = i
    table["hours_since_storm"] = since
    hour = (when - days.astype("datetime64[h]")).astype(int)
    weekday = np.array([d.weekday() for d in dates])
    marks = contests.by_hour(min(years), max(years))
    names, modes, bands = [], [], []
    for d, h in zip(dates, hour):
        some = marks.get((d, int(h)), ())
        names.append("+".join(c.name for c in some) or None)
        modes.append("+".join(sorted({c.mode for c in some})) or None)
        bands.append("+".join(sorted({b for c in some for b in c.bands}, key=lambda b: -int(b[:-1]))) or None)
    con = duckdb.connect()
    import pandas

    con.register("t", pandas.DataFrame({
        "day": dates, "utc_hour": hour.astype(np.int8),
        **{name: values for name, values in table.items()},
        "weekday": weekday.astype(np.int8), "weekend": weekday >= 5,
        "contest": names, "contest_modes": modes, "contest_bands": bands}))
    target.parent.mkdir(parents=True, exist_ok=True)
    con.sql(f"COPY (SELECT CAST(day AS DATE) AS day, * EXCLUDE (day) FROM t ORDER BY day, utc_hour) TO '{target}' (FORMAT parquet, COMPRESSION zstd)")
    return {name: float(np.mean(~np.isnan(values))) for name, values in table.items()}
