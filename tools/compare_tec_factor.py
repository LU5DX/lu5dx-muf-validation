"""The TEC correction factor of the real-time product against the rapid one, cell by cell, for one day.

The factor is the square root of TEC over the median TEC of the 15 days before it (the correction of the
study, mufval.pilot), read from the hourly tables out/tec-hourly[-<product>]/<year>.npz. A table that is not
there is built from the files already downloaded, out/tec-<product>/<year>/*.Z.

The two products are compared on every cell and hour of the day: correlation, bias, mean and RMS of the
difference, the mean and median of the relative difference (real time minus rapid, over the rapid), and the
same figures in three latitude bands (up to 30 degrees, 30 to 60, and beyond 60).

    python tools/compare_tec_factor.py [--day YYYY-MM-DD] [--rapid uqrg] [--realtime usrg]
"""

import argparse
import datetime as dt
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mufval import pilot, tec, tecgrid  # noqa: E402

BANDS = ((0.0, 30.0), (30.0, 60.0), (60.0, 90.0))


def ensure_table(product, year):
    """Build the hourly table of a year of a product when it is not there. Returns its folder."""
    folder = tecgrid.yearly_folder(product)
    target = folder / f"{year}.npz"
    if not target.is_file():
        got = tecgrid.build_year(year, product=product)
        if not got["days"]:
            raise SystemExit(f"no {product} files under {tec.PRODUCTS[product]['folder']}: "
                             f"python -m mufval.cli tec-fetch --product {product} --days ...")
    return folder


def root_on(day, folder):
    """(lat, lon, root): the square root of TEC over the median TEC of the 15 days before, [hour, lat, lon]."""
    days, lat, lon, cube = tecgrid.load_year(day.year, folder)
    ratio = pilot.rolling_ratio_fast(cube)          # NaN where fewer than 10 of the 15 days before have a value
    with np.errstate(invalid="ignore"):
        root = np.sqrt(ratio)
    index = {d: i for i, d in enumerate(days.astype(object))}
    if day not in index:
        raise SystemExit(f"{day} is not in {folder}")
    return lat, lon, root[index[day]]


def figures(a, b):
    """(n, correlation, bias, mean |diff|, RMS, mean relative, median relative) over the cells with both."""
    valid = ~np.isnan(a) & ~np.isnan(b)
    x, y = a[valid], b[valid]
    n = int(valid.sum())
    if n < 2:
        return n, float("nan"), float("nan"), float("nan"), float("nan"), float("nan"), float("nan")
    diff = y - x
    rel = np.where(x != 0, diff / x, np.nan)
    return (n, float(np.corrcoef(x, y)[0, 1]), float(np.mean(diff)), float(np.mean(np.abs(diff))),
            float(np.sqrt(np.mean(diff ** 2))), float(np.nanmean(rel)), float(np.nanmedian(rel)))


def main():
    ap = argparse.ArgumentParser(description="the TEC correction factor of two products, cell by cell, for one day")
    ap.add_argument("--day", default="2026-01-01")
    ap.add_argument("--rapid", default="uqrg")
    ap.add_argument("--realtime", default="usrg")
    args = ap.parse_args()
    day = dt.date.fromisoformat(args.day)

    folder_rapid = ensure_table(args.rapid, day.year)
    folder_rt = ensure_table(args.realtime, day.year)
    for year in (day.year - 1, day.year):           # the median needs the last days of the year before
        ensure_table(args.rapid, year)
        ensure_table(args.realtime, year)

    lat, _, rapid = root_on(day, folder_rapid)
    _, _, realtime = root_on(day, folder_rt)

    def row(title, a, b):
        n, corr, bias, mean_abs, rms, mean_rel, med_rel = figures(a, b)
        print(f"{title:26s} {n:9,d}   corr {corr:7.4f}   bias {bias:+7.4f}   mean|d| {mean_abs:7.4f}   "
              f"rms {rms:7.4f}   rel mean {mean_rel:+8.3%}   rel median {med_rel:+8.3%}")

    print(f"correction factor (sqrt of TEC over its 15-day median) on {day}: {args.realtime} against {args.rapid}")
    print(f"relative difference: ({args.realtime} - {args.rapid}) / {args.rapid}")
    print()
    print(f"{'':26s} {'cells':>9s}   " + " ".join(f"{h:>10s}" for h in ("corr", "bias", "mean|d|", "rms", "rel mean", "rel med")))
    row("all cells", rapid, realtime)
    for low, high in BANDS:
        pick = (np.abs(lat) >= low) if low == 0.0 else (np.abs(lat) > low)   # the equator is in the first band
        if high < 90.0:
            pick &= np.abs(lat) <= high
        row(f"{low:g} to {high:g} degrees", rapid[:, pick, :], realtime[:, pick, :])


if __name__ == "__main__":
    main()
