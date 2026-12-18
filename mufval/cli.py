"""Commands of the study.

    python -m mufval.cli places      where each station heard was (private/station-places.parquet)
    python -m mufval.cli spots       the base table by day, hour, band and locators (out/spots-hourly.parquet)
"""

import argparse
import time

from . import paths, places, spots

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


def main(argv=None):
    cl = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cl.add_argument("--archive", help="folder with rbn-parquet/, station-grids.csv and skimmer-grids.csv "
                                      "(or set MUFVAL_ARCHIVE)")
    sub = cl.add_subparsers(dest="command", required=True)
    sub.add_parser("places", help="where each station heard was").set_defaults(run=cmd_places)
    sp = sub.add_parser("spots", help="the base table by day, hour, band and locators")
    sp.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    sp.set_defaults(run=cmd_spots)
    args = cl.parse_args(argv)
    args.run(args)


if __name__ == "__main__":
    main()
