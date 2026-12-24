"""Diagnostics on the real-time TEC (USRG) against the rapid one (UQRG), on the 16 days already downloaded.

Exploratory, over a sample of 16 days; not part of the results of the study.

Four views, all from the files on hand, no beacons scored, nothing added to the plan:

    a. the correction factor (sqrt of TEC over its 15-day median) compared cell by cell, for the days that
       have a median;
    b. the standard deviation of each factor by itself, total and by latitude band, beside the RMS of the
       difference;
    c. the time offset: the correlation of the raw 15-minute TEC with the real time shifted by -30, -15,
       0, +15 and +30 minutes;
    d. the same figures as (a) and (b) on the cells of the points of reflection of the paths of section
       6.2 only, in the hours of daylight.

The real-time files of 18, 19 and 21 December are incomplete (93, 83 and 36 maps of 96), which pushes the
first day with a median to 30 December.
"""

import datetime as dt
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mufval import beacons, dataset, geo, pilot, tec, tecgrid

START = dt.date(2025, 12, 17)
DAYS = [START + dt.timedelta(days=k) for k in range(16)]          # 17 Dec 2025 .. 1 Jan 2026
BANDS = ((0.0, 30.0), (30.0, 60.0), (60.0, 90.0))


def root_on(day, product):
    """(lat, lon, root[hour, lat, lon]): sqrt of TEC over the median of the 15 days before, from the hourly table."""
    folder = tecgrid.yearly_folder(product)
    days, lat, lon, cube = tecgrid.load_year(day.year, folder)
    ratio = pilot.rolling_ratio_fast(cube)
    with np.errstate(invalid="ignore"):
        root = np.sqrt(ratio)
    index = {d: i for i, d in enumerate(days.astype(object))}
    return lat, lon, root[index[day]]


def figures(a, b):
    """(n, corr, bias, mean|d|, rms, rel mean, rel median) over the cells with both."""
    valid = ~np.isnan(a) & ~np.isnan(b)
    x, y = a[valid], b[valid]
    n = int(valid.sum())
    if n < 2:
        return n, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan
    diff = y - x
    rel = np.where(x != 0, diff / x, np.nan)
    return (n, float(np.corrcoef(x, y)[0, 1]), float(np.mean(diff)), float(np.mean(np.abs(diff))),
            float(np.sqrt(np.mean(diff ** 2))), float(np.nanmean(rel)), float(np.nanmedian(rel)))


def stds(a, b):
    """(std of a, std of b, rms of a - b) over the cells with both, of [hour, lat, lon] arrays."""
    valid = ~np.isnan(a) & ~np.isnan(b)
    return (float(np.nanstd(a[valid])), float(np.nanstd(b[valid])),
            float(np.sqrt(np.mean((b[valid] - a[valid]) ** 2))))


def band_pick(lat, low, high):
    """[lat] bool of a latitude band; the equator belongs to the first band."""
    pick = (np.abs(lat) >= low) if low == 0.0 else (np.abs(lat) > low)
    if high < 90.0:
        pick &= np.abs(lat) <= high
    return pick


def sun_elev(lat, lon, day, hour):
    """Elevation of the Sun in degrees, at the middle of the hour; lat, lon, hour broadcast together."""
    decl = -23.44 * np.cos(np.radians(360.0 / 365.0 * (day.timetuple().tm_yday + 10)))
    hra = 15.0 * (hour + 0.5 + lon / 15.0 - 12.0)
    with np.errstate(invalid="ignore"):
        return np.degrees(np.arcsin(np.sin(np.radians(lat)) * np.sin(np.radians(decl))
                                    + np.cos(np.radians(lat)) * np.cos(np.radians(decl)) * np.cos(np.radians(hra))))


def raw_maps(day, product):
    """(lat, lon, maps[n, lat, lon]) of the raw 15-minute TEC of a day."""
    lat, lon, maps, _, _ = tecgrid.read_ionex(tec.file_of(day, product))
    return lat, lon, maps


def desfase(uq, us, label=""):
    """Correlation of the raw TEC with the real time shifted, over aligned [n_maps, n_cells] arrays."""
    valid = ~np.isnan(uq) & ~np.isnan(us)
    print(f"{label}  shift    correlation")
    for s in (-2, -1, 0, 1, 2):                                 # maps, 15 minutes each
        a = uq[max(0, -s): len(uq) - max(0, s)]
        b = us[max(0, s): len(us) - max(0, -s)]
        v = valid[max(0, -s): len(uq) - max(0, s)] & valid[max(0, s): len(us) - max(0, -s)]
        x, y = a[v], b[v]
        print(f"{label}  {s * 15:+5d} min   {np.corrcoef(x, y)[0, 1]:8.4f}")


def reflection_cells(lat, lon):
    """The (i, j) grid cells of the points of reflection of the paths of section 6.2."""
    con = dataset.connect()
    pairs = con.sql("SELECT DISTINCT beacon, de_grid FROM sonde_predictions").fetchall()
    cells = set()
    for beacon, grid in pairs:
        a = beacons.place(beacon)
        b = geo.grid_centre(grid)
        length, point = geo.along(a, b, geo.SHORT)
        hops = max(1, int(np.ceil(length / dataset.SONDE_HOP)))
        if length < dataset.SONDE_SHORTEST or hops > 3:
            continue
        each = length / hops
        spots = [point(length / 2)] if hops == 1 else [point(each / 2), point(length - each / 2)]
        for la, lo in spots:
            cells.add((int(np.argmin(np.abs(lat - la))), int(np.argmin(np.abs(lon - lo)))))
    return cells


def main():
    lat, lon, _ = root_on(dt.date(2025, 12, 31), "uqrg")

    # how complete the real-time files are
    print("real-time files: maps of 96")
    complete = []
    for day in DAYS:
        _, _, maps = raw_maps(day, "usrg")
        flag = "" if maps.shape[0] == 96 else f"   <-- incomplete ({maps.shape[0]} maps)"
        if maps.shape[0] == 96:
            complete.append(day)
        print(f"  {day}  {maps.shape[0]:3d}{flag}")

    # the days that have a median (the real time has 10 of the 15 days before)
    median_days = []
    for day in DAYS:
        _, _, us = root_on(day, "usrg")
        if np.isfinite(us).any():
            median_days.append(day)
    print(f"\ndays with a median: {', '.join(str(d) for d in median_days)}")

    print("\na. the correction factor, cell by cell, for the days that have a median")
    print(f"  {'day':12s} {'cells':>9s}   corr    bias   mean|d|    rms   rel mean   rel med")
    pooled = []
    for day in median_days:
        _, _, uq = root_on(day, "uqrg")
        _, _, us = root_on(day, "usrg")
        pooled.append((uq, us))
        n, corr, bias, m, rms, rm, rmd = figures(uq, us)
        print(f"  {day}  {n:9,d}   {corr:6.4f} {bias:+7.4f} {m:8.4f} {rms:7.4f} {rm:+8.2%} {rmd:+8.2%}")

    print("\nb. the standard deviation of each factor, and the RMS of the difference (the days pooled)")
    uq = np.concatenate([p[0] for p in pooled])
    us = np.concatenate([p[1] for p in pooled])
    print(f"  {'band':10s}   std(uqrg)   std(usrg)   rms(diff)")
    sa, sb, r = stds(uq, us)
    print(f"  {'all':10s}   {sa:9.4f} {sb:11.4f} {r:10.4f}")
    for low, high in BANDS:
        pick = band_pick(lat, low, high)
        sa, sb, r = stds(uq[:, pick, :], us[:, pick, :])
        print(f"  {low:g}-{high:g}°{'':6s}   {sa:9.4f} {sb:11.4f} {r:10.4f}")

    # c: the time offset on the complete days (both products have 96 maps, aligned)
    print("\nc. the time offset: correlation of the raw 15-minute TEC with the real time shifted")
    uqs, uss = [], []
    for day in complete:
        _, _, uqm = raw_maps(day, "uqrg")
        _, _, usm = raw_maps(day, "usrg")
        uqs.append(uqm[:96].reshape(96, -1))
        uss.append(usm.reshape(96, -1))
    desfase(np.concatenate(uqs), np.concatenate(uss), "  all cells")

    # d: the reflection cells, daylight hours
    print("\nd. the same figures on the cells of the points of reflection of section 6.2, in daylight")
    cells = reflection_cells(lat, lon)
    if not cells:
        print("  no reflection cells found")
        return
    print(f"  {len(cells)} cells, from the paths of section 6.2")
    dq, ds = [], []
    for day in median_days:
        _, _, uq = root_on(day, "uqrg")
        _, _, us = root_on(day, "usrg")
        daylit = np.zeros((24, lat.size, lon.size), dtype=bool)
        for i, j in cells:
            elev = sun_elev(lat[i], lon[j], day, np.arange(24))
            daylit[np.arange(24), i, j] = elev > 0.0
        dq.append(np.where(daylit, uq, np.nan))
        ds.append(np.where(daylit, us, np.nan))
    dq, ds = np.concatenate(dq), np.concatenate(ds)
    n, corr, bias, m, rms, rm, rmd = figures(dq, ds)
    sa, sb, _ = stds(dq, ds)
    print(f"  cells in daylight: {n:,d}")
    print(f"  corr {corr:.4f}   bias {bias:+.4f}   mean|d| {m:.4f}   rms {rms:.4f}   rel mean {rm:+.2%}   rel median {rmd:+.2%}")
    print(f"  std(uqrg) {sa:.4f}   std(usrg) {sb:.4f}")

    print("\n  (d) the time offset on the same reflection cells:")
    uqs, uss = [], []
    for day in complete:
        _, _, uqm = raw_maps(day, "uqrg")
        _, _, usm = raw_maps(day, "usrg")
        pick = np.zeros(uqm.shape[1:], dtype=bool)
        for i, j in cells:
            pick[i, j] = True
        uqs.append(uqm[:96][:, pick].reshape(96, -1))
        uss.append(usm[:, pick].reshape(96, -1))
    desfase(np.concatenate(uqs), np.concatenate(uss), "  reflection cells")


if __name__ == "__main__":
    main()
