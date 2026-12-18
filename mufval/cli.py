"""Commands of the study.

    python -m mufval.cli places      where each station heard was (private/station-places.parquet)
    python -m mufval.cli spots       the base table by day, hour, band and locators (out/spots-hourly.parquet)
    python -m mufval.cli tec-fetch   download the global TEC maps of the years of the study (out/tec/)
    python -m mufval.cli tec-table   the maps as one table by day, hour and cell (out/tec-hourly.npz)
"""

import argparse
import time

from . import paths, places, spots, tec

PLACES = paths.PRIVATE / "station-places.parquet"
SPOTS = paths.OUT / "spots-hourly.parquet"


def cmd_places(args):
    folder = paths.archive(args.archive)
    counts = places.build(folder, PLACES)
    total = sum(counts.values())
    print(f"{PLACES}: {total:,d} callsigns with a place")
    for level in (places.LOCATOR, places.REGION):
        some = {source: n for (lvl, source), n in counts.items() if lvl == level}
        print(f"  {level:8s} {sum(some.values()):8,d}   " + ", ".join(f"{s} {n:,d}" for s, n in some.items()))


def cmd_spots(args):
    folder = paths.archive(args.archive)
    if not PLACES.is_file():
        raise SystemExit(f"no {PLACES}: python -m mufval.cli places")
    started = time.perf_counter()
    done = spots.build(folder, PLACES, SPOTS, years=args.years)
    read = done["read"] or 1
    print(f"{SPOTS}: {done['rows']:,d} rows, {time.perf_counter() - started:.0f} s")
    print(f"  spots read in {', '.join(paths.BANDS)} of {', '.join(map(str, args.years))}: {done['read']:,d}")
    print(f"  kept                              {done['kept']:12,d}  {done['kept'] / read:6.1%}")
    print(f"    of them, station by region only {done['region']:12,d}  {done['region'] / read:6.1%}")
    print(f"  left out, station without a place {done['no_station']:12,d}  {done['no_station'] / read:6.1%}")
    print(f"  left out, skimmer without a place {done['no_skimmer']:12,d}  {done['no_skimmer'] / read:6.1%}")


def cmd_tec_fetch(args):
    days = tec.days_for(args.years)
    print(f"{len(days):,d} days wanted ({days[0]} to {days[-1]}), from {tec.BASE}")
    started = time.perf_counter()

    def report(done, total):
        print(f"\r{done:,d}/{total:,d} days, {time.perf_counter() - started:.0f} s   ", end="", flush=True)

    try:
        results = tec.fetch(args.years, workers=args.workers, pause=args.pause, report=report)
    except KeyboardInterrupt:
        raise SystemExit("\nstopped; what was downloaded is kept, run it again to go on")
    counts = {}
    for result in results.values():
        kind = result if result in ("have", "new", "missing") else "failed"
        counts[kind] = counts.get(kind, 0) + 1
    size = sum(f.stat().st_size for f in tec.FOLDER.rglob("*.Z")) / 1e6
    print(f"\r{tec.FOLDER}: already there {counts.get('have', 0):,d}, downloaded {counts.get('new', 0):,d}, "
          f"not on the server {counts.get('missing', 0):,d}, failed {counts.get('failed', 0):,d}; {size:,.0f} MB in all")
    for label, kind in (("not on the server", "missing"), ("failed", None)):
        some = sorted(day for day, result in results.items()
                      if (result == kind if kind else result not in ("have", "new", "missing")))
        if some:
            shown = ", ".join(f"{day}" + ("" if kind else f" ({results[day]})") for day in some[:12])
            print(f"  {label}: {shown}{' ...' if len(some) > 12 else ''}")
    if counts.get("failed"):
        print("  run it again to try the failed ones")


def cmd_tec_table(args):
    from . import tecgrid   # numpy is needed only here

    days = tec.days_for(args.years)
    started = time.perf_counter()

    def report(done, total):
        print(f"\r{done:,d}/{total:,d} files read, {time.perf_counter() - started:.0f} s   ", end="", flush=True)

    done = tecgrid.build(days, workers=args.workers, report=report)
    n, hours, nlat, nlon = done["shape"]
    size = tecgrid.TARGET.stat().st_size / 1e6
    print(f"\r{tecgrid.TARGET}: {n:,d} days of {done['wanted']:,d} wanted, {hours} hours, grid {nlat} x {nlon}; "
          f"{size:,.0f} MB, {time.perf_counter() - started:.0f} s")
    print(f"  cells without a value: {done['missing_cells']:.2%}")
    for day, problem in done["bad"][:10]:
        print(f"  could not read {day}: {problem}")
    rows = tecgrid.check_storm()
    if rows:
        print("  global mean TEC on 2024-05-11 (maps of the hour itself), plain mean over the grid / weighted by area:")
        for hour, median, instant, median_w, instant_w in rows:
            print(f"    {hour:02d} UT   median of the 15 days before {median:5.1f} / {median_w:5.1f}"
                  f"   that day {instant:5.1f} / {instant_w:5.1f}   change {instant / median - 1:+.1%} / {instant_w / median_w - 1:+.1%}")


def main(argv=None):
    cl = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cl.add_argument("--archive", help="folder with rbn-parquet/, station-grids.csv and skimmer-grids.csv "
                                      "(or set MUFVAL_ARCHIVE)")
    sub = cl.add_subparsers(dest="command", required=True)
    sub.add_parser("places", help="where each station heard was").set_defaults(run=cmd_places)
    sp = sub.add_parser("spots", help="the base table by day, hour, band and locators")
    sp.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    sp.set_defaults(run=cmd_spots)
    tf = sub.add_parser("tec-fetch", help="download the global TEC maps (UPC-IonSAT, a map every 15 minutes)")
    tf.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    tf.add_argument("--workers", type=int, default=2, help="downloads at the same time")
    tf.add_argument("--pause", type=float, default=0.3, help="seconds each of them waits after a download")
    tf.set_defaults(run=cmd_tec_fetch)
    tt = sub.add_parser("tec-table", help="the TEC maps as one table by day, hour and cell")
    tt.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    tt.add_argument("--workers", type=int, default=4, help="files read at the same time")
    tt.set_defaults(run=cmd_tec_table)
    args = cl.parse_args(argv)
    args.run(args)


if __name__ == "__main__":
    main()
