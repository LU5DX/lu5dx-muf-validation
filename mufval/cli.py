"""Commands of the study.

    python -m mufval.cli places      where each station heard was (private/station-places.parquet)
    python -m mufval.cli spots       the base table by day, hour, band and locators (out/spots-hourly/)
    python -m mufval.cli tec-fetch   download the global TEC maps of the years of the study (out/tec/)
    python -m mufval.cli tec-table   the maps as one table by day, hour and cell (out/tec-hourly.npz)
    python -m mufval.cli median      the monthly median foF2 and M(3000)F2 on the same grid (out/median.npz)
    python -m mufval.cli pilot       for the paths of the pilot, what was heard against what each predictor gives
    python -m mufval.cli pilot-skill the same with the hours in which both ends were on the air: hits and false alarms
    python -m mufval.cli pilot-history the same against a predictor made of what was heard in other years
    python -m mufval.cli pilot-ci    the same scores with intervals from resampling whole days
    python -m mufval.cli pilot-misses by UTC hour, the hours heard that the median MUF gave as closed
    python -m mufval.cli beacons     the tables of the NCDXF beacons, from the archive
    python -m mufval.cli beacon-ci   the MUF predictors against the beacons heard at skimmers
    python -m mufval.cli beacon-recovered the hours given as closed that the TEC correction opens
    python -m mufval.cli data-base   the base tables of the data set, from the archive (stations, beacons)
    python -m mufval.cli data-predictions  the predicted MUF of every pair, for the years with TEC maps
    python -m mufval.cli data-cases  the table of analysis, from the base tables
    python -m mufval.cli q "SQL"     a question to the data set
    python -m mufval.cli data-hours  the conditions of each UTC hour, downloaded and put in one table
    python -m mufval.cli beacon-near the stations near each beacon heard by each skimmer
    python -m mufval.cli beacon-activity the beacon heard against the stations near it heard
    python -m mufval.cli beacon-pairs how many pairs of beacon and skimmer can be scored
    python -m mufval.cli sonde-fetch download foF2 measured by ionosondes, by station and month (out/giro/)
    python -m mufval.cli sonde-check the monthly median of the maps against the one measured by the ionosondes
    python -m mufval.cli sonde-cover which paths have an ionosonde near their points of reflection
    python -m mufval.cli sonde-transfer foF2 at one ionosonde from another one, against the TEC correction
    python -m mufval.cli sonde-daily day by day at the ionosondes: the median and the median with TEC against foF2
"""

import argparse
import sys
import time
from pathlib import Path

from . import paths, places, spots, tec

PLACES = paths.PRIVATE / "station-places.parquet"
SPOTS_FOLDER = paths.OUT / "spots-hourly"
SPOTS = str(SPOTS_FOLDER / "*.parquet")       # every year together, as DuckDB reads it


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

    def report(year, rows, kept, read):
        print(f"  {year}: {rows:11,d} rows, {kept:12,d} spots kept of {read:12,d} ({kept / max(read, 1):5.1%}), "
              f"{time.perf_counter() - started:5.0f} s", flush=True)

    print(f"{SPOTS_FOLDER}/<year>.parquet, a year at a time:")
    done = spots.build(folder, PLACES, SPOTS_FOLDER, years=args.years, report=report, memory=args.memory)
    read = done["read"] or 1
    print(f"{len(done['years'])} years, {done['rows']:,d} rows, {time.perf_counter() - started:.0f} s")
    print(f"  spots read in {', '.join(paths.BANDS)}: {done['read']:,d}")
    print(f"  kept                              {done['kept']:12,d}  {done['kept'] / read:6.1%}")
    print(f"    of them, station by region only {done['region']:12,d}  {done['region'] / read:6.1%}")
    print(f"  left out, station without a place {done['no_station']:12,d}  {done['no_station'] / read:6.1%}")
    print(f"  left out, skimmer without a place {done['no_skimmer']:12,d}  {done['no_skimmer'] / read:6.1%}")


def cmd_tec_fetch(args):
    import datetime as dt

    info = tec.PRODUCTS[args.product]
    if info.get("realtime") and not args.days:
        raise SystemExit("the real-time products are fetched by day: give --days YYYY-MM-DD ... (no --years)")
    if info.get("realtime") and args.workers is not None and args.workers > 1:
        raise SystemExit("the real-time products are fetched one at a time: --workers > 1 is not allowed")
    days = [dt.date.fromisoformat(day) for day in args.days] if args.days else tec.days_for(args.years)
    folder = info["folder"]
    print(f"{len(days):,d} days wanted ({days[0]} to {days[-1]}), from {info['base']}")
    started = time.perf_counter()

    def report(done, total):
        print(f"\r{done:,d}/{total:,d} days, {time.perf_counter() - started:.0f} s   ", end="", flush=True)

    try:
        results = tec.fetch(days=days, product=args.product, workers=args.workers, pause=args.pause, report=report)
    except KeyboardInterrupt:
        raise SystemExit("\nstopped; what was downloaded is kept, run it again to go on")
    counts = {}
    for result in results.values():
        kind = result if result in ("have", "new", "missing") else "failed"
        counts[kind] = counts.get(kind, 0) + 1
    size = sum(f.stat().st_size for f in folder.rglob("*.Z")) / 1e6
    print(f"\r{folder}: already there {counts.get('have', 0):,d}, downloaded {counts.get('new', 0):,d}, "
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
    target = tecgrid.TARGET if args.product == "uqrg" else paths.OUT / f"tec-hourly-{args.product}.npz"
    started = time.perf_counter()

    def report(done, total):
        print(f"\r{done:,d}/{total:,d} files read, {time.perf_counter() - started:.0f} s   ", end="", flush=True)

    done = tecgrid.build(days, product=args.product, target=target, workers=args.workers, report=report)
    n, hours, nlat, nlon = done["shape"]
    size = target.stat().st_size / 1e6
    print(f"\r{target}: {n:,d} days of {done['wanted']:,d} wanted, {hours} hours, grid {nlat} x {nlon}; "
          f"{size:,.0f} MB, {time.perf_counter() - started:.0f} s")
    print(f"  cells without a value: {done['missing_cells']:.2%}")
    for day, problem in done["bad"][:10]:
        print(f"  could not read {day}: {problem}")
    rows = tecgrid.check_storm() if args.product == "uqrg" else None
    if rows:
        print("  global mean TEC on 2024-05-11 (maps of the hour itself), plain mean over the grid / weighted by area:")
        for hour, median, instant, median_w, instant_w in rows:
            print(f"    {hour:02d} UT   median of the 15 days before {median:5.1f} / {median_w:5.1f}"
                  f"   that day {instant:5.1f} / {instant_w:5.1f}   change {instant / median - 1:+.1%} / {instant_w / median_w - 1:+.1%}")


def cmd_index_check(args):
    from . import solar

    source = paths.OUT / solar.IG_RZ
    table = solar.read_ig_rz(source, estimated=False)
    smoothed, monthly = solar.read_silso(Path(args.smoothed)), solar.read_silso(Path(args.monthly))
    fit = {"previous": ((2014, 4), (2019, 12)), "current": ((2024, 10), (2100, 1))}[args.fit]
    if args.fit == "current":
        fit = (fit[0], max(k for k in table if k in smoothed and abs(table[k][1] - smoothed[k]) <= 1.0))
    last = (args.last, 12)
    done = solar.estimate(table, smoothed, monthly, last, fit)
    slope, intercept = done["line"]
    y, m = done["agree_until"]
    print(f"{source}: its Rz12 agrees with the smoothed sunspot number observed (SILSO) up to {y}-{m:02d}; after that it is a forecast")
    print(f"observed smoothed numbers up to {max(smoothed)[0]}-{max(smoothed)[1]:02d}, monthly means up to {max(monthly)[0]}-{max(monthly)[1]:02d}")
    print(f"IG12 = {slope:.4f} Rz12 {intercept:+.2f}, fitted to the months of the file from {fit[0][0]}-{fit[0][1]:02d} to {fit[1][0]}-{fit[1][1]:02d}")
    print("  the line against the IG12 of the file in the last twelve months in which the file is observed:")
    print("    month     file   line   line - file")
    for (yy, mm), ig, line in done["check"]:
        print(f"    {yy}-{mm:02d}  {ig:6.1f} {line:6.1f}   {line - ig:+6.1f}")
    errors = [line - ig for _, ig, line in done["check"]]
    print(f"    mean {sum(errors) / len(errors):+.1f}, largest {max(errors, key=abs):+.1f}")
    print("  the months of the forecast:")
    print("    month     IG12 file  estimated     Rz12 file  estimated   Rz12 from")
    for (yy, mm), ig, rz, how, ig_file, rz_file in done["months"]:
        print(f"    {yy}-{mm:02d}     {ig_file:6.1f}     {ig:6.1f}        {rz_file:6.1f}     {rz:6.1f}   {how}")
    target = source.with_name(solar.ESTIMATED)
    if args.write:
        lines = ["year,month,ig12,rz12,rz12_from"] + [f"{k[0]},{k[1]},{ig:.1f},{rz:.1f},{how}" for k, ig, rz, how, _, _ in done["months"]]
        target.write_text("\n".join(lines) + "\n")
        print(f"written {target}: read from now on in place of those months of the file")
    else:
        print(f"nothing written; with --write these months go to {target}" + (" (one is there now)" if target.is_file() else ""))


def cmd_median(args):
    import numpy as np

    from . import median, tecgrid

    from . import solar

    indices = paths.OUT / solar.IG_RZ
    if not indices.is_file():
        raise SystemExit(f"no {indices}: save there the file https://irimodel.org/indices/ig_rz.dat")
    if not tecgrid.TARGET.is_file():
        raise SystemExit(f"no {tecgrid.TARGET}: python -m mufval.cli tec-table")
    grid = np.load(tecgrid.TARGET)
    started = time.perf_counter()

    def report(done, total):
        print(f"\r{done}/{total} months, {time.perf_counter() - started:.0f} s   ", end="", flush=True)

    target = Path(args.out) if args.out else median.TARGET
    done = median.build(indices, args.years, grid["lat"], grid["lon"], target=target, report=report, floor=args.ig_floor,
                        offset=args.offset)
    print(f"\r{target}: {len(done['months'])} months, {target.stat().st_size / 1e6:,.0f} MB, "
          f"{time.perf_counter() - started:.0f} s" + ("" if args.ig_floor is None else f"; IG12 not below {args.ig_floor:g}")
          + f"; maps taken {args.offset * 60:.0f} minutes after the hour")
    print(f"  indices of {indices}, month by month (the maps are taken at IG12):")
    for year in sorted(args.years):
        some = [(g, r) for (y, _), g, r in zip(done["months"], done["ig12"], done["rz12"]) if y == year]
        print(f"    {year}  IG12 " + " ".join(f"{g:5.1f}" for g, _ in some))
        print(f"          Rz12 " + " ".join(f"{r:5.1f}" for _, r in some))
    table = median.Median(target)
    print("  median foF2 in MHz at some places (cell of the grid nearest to each), March of each year:")
    places_ = (("Buenos Aires", -34.6, -58.4), ("Paris", 48.9, 2.3), ("Ebre", 40.8, 0.5), ("Ascension", -7.9, -14.4))
    for name, lat, lon in places_:
        i, j = table.cell(lat, lon)
        for year in sorted(args.years):
            fof2, m3000 = table.month(year, 3)
            hours = " ".join(f"{fof2[h, i, j]:4.1f}" for h in range(0, 24, 2))
            print(f"    {name:12s} {year}  UT 00,02..22: {hours}   M3000 at 14 UT {m3000[14, i, j]:.2f}")


def cmd_pilot(args):
    from . import geo, pilot

    for name in args.paths:
        first, second = pilot.PATHS[name]
        rows, predicted = pilot.summary(name, args.years, SPOTS, median_file=Path(args.median))
        print(f"\n{name}: {first[0]} (within {first[3]} km) and {second[0]} (within {second[3]} km), "
              f"{predicted[geo.SHORT]['length']:,.0f} km the short path")
        for way in (geo.SHORT, geo.LONG):
            points = ", ".join(f"{lat:+.1f} {lon:+.1f}" for lat, lon in predicted[way]["points"])
            print(f"  control points, {way:5s} way: {points}")
        print("  hours in which the band was the highest heard, and how the predicted MUF stands against it")
        print("  (explained: MUF by either path at or above the band; margin: MUF over the frequency of the band)")
        print("    year band  hours   median: explained  margin    with TEC: explained  margin   only by the long path")
        for year, band, hours, med_ok, med_margin, tec_ok, tec_margin, only_long in rows:
            print(f"    {year} {band:4s} {hours:6,d}   {med_ok:17.1%} {med_margin:7.2f}   {tec_ok:19.1%} {tec_margin:7.2f}"
                  f"   {only_long:10.1%}")


def cmd_pilot_skill(args):
    from . import pilot

    print("over the hours in which both ends were on the air on the band (testable hours):")
    print("  heard: share with a spot between the two ends      hits: share of the hours heard given as open")
    print("  false: share of the hours not heard given as open  auc: separation of heard from not heard (0.5 chance, 1 perfect)")
    print("  edge: the hours in which the median puts the MUF within 15 % of the band")
    for name in args.paths:
        first, second = pilot.PATHS[name]
        print(f"\n{name}: {first[0]} and {second[0]}")
        print("    year band  testable  heard   median: hits false   auc    with TEC: hits false   auc    edge: hours  auc median  auc TEC")
        for (year, band, n, heard, h1, f1, a1, h2, f2, a2, n_edge, e1, e2) in pilot.skill(name, args.years, SPOTS, Path(args.median)):
            print(f"    {year} {band:4s} {n:8,d} {heard:6.1%}   {h1:11.1%} {f1:5.1%} {a1:5.3f}   {h2:13.1%} {f2:5.1%} {a2:5.3f}"
                  f"   {n_edge:11,d} {e1:10.3f} {e2:8.3f}")


def cmd_pilot_history(args):
    import duckdb

    from . import pilot, solar

    ig12 = {key: value[0] for key, value in solar.read_ig_rz(paths.OUT / solar.IG_RZ).items()}
    all_years = [row[0] for row in duckdb.sql(f"SELECT DISTINCT year(day) FROM '{SPOTS}' ORDER BY 1").fetchall()]
    print(f"history from the years in {SPOTS}: {all_years[0]} to {all_years[-1]}; the year being predicted is never used")
    print("separation of the hours heard from the ones not heard, over the testable hours (0.5 chance, 1 perfect)")
    print("  median: MUF of the monthly median    TEC: the same with the TEC correction")
    print("  history: share heard in other years at the same hour, time of the year and solar level")
    print("  hist+TEC: the history moved by what TEC says of the day")
    for name in args.paths:
        first, second = pilot.PATHS[name]
        print(f"\n{name}: {first[0]} and {second[0]}")
        for label, rows in pilot.skill_with_history(name, args.years, SPOTS, ig12, all_years, Path(args.median)):
            print(f"  {label}")
            print("    year band  testable  heard   median    TEC  history  hist+TEC    edge: hours  median    TEC  history  hist+TEC")
            for (year, band, n, heard, a1, a2, a3, a4, n_edge, e1, e2, e3, e4) in rows:
                print(f"    {year} {band:4s} {n:8,d} {heard:6.1%}   {a1:6.3f} {a2:6.3f}  {a3:7.3f}  {a4:8.3f}"
                      f"   {n_edge:11,d}  {e1:6.3f} {e2:6.3f}  {e3:7.3f}  {e4:8.3f}")


def _muf_choice(text: str):
    """("p1240", 4000.0) from "p1240@4000"; ("simple", None) from "simple"."""
    from . import pilot

    name, _, cap = text.partition("@")
    if name not in pilot.MUF_METHODS or (cap and name == "simple"):
        raise SystemExit(f"--muf takes {', '.join(pilot.MUF_METHODS)}, and p1240@4000 for a longest hop limited to 4000 km")
    return name, (float(cap) if cap else None)


def cmd_pilot_ci(args):
    import duckdb

    from . import boot, pilot, solar

    choices = [(text, *_muf_choice(text)) for text in args.muf]
    ig12 = {key: value[0] for key, value in solar.read_ig_rz(paths.OUT / solar.IG_RZ).items()}
    all_years = [row[0] for row in duckdb.sql(f"SELECT DISTINCT year(day) FROM '{SPOTS}' ORDER BY 1").fetchall()]
    seen = {}
    for name in args.paths:
        seen[name] = pilot.observed(name, args.years, SPOTS, ig12, all_years)
        print(f"{name}: read", file=sys.stderr, flush=True)

    def cell(value):
        point, low, high = value
        return f"{point:6.3f} [{low:5.3f}, {high:5.3f}]" if point == point else "     -                "

    def signed(value):
        point, low, high = value
        mark = "*" if low == low and (low > 0 or high < 0) else " "
        return f"{point:+6.3f} [{low:+6.3f}, {high:+6.3f}]{mark}" if point == point else "      -                  "

    for text, muf, cap in choices:
        groups = []
        for name in args.paths:
            for label, grouped in pilot.scored_cases(name, args.years, SPOTS, ig12, all_years, Path(args.median),
                                                     muf=muf, cap=cap, seen=seen[name]):
                for (year, band), cases in sorted(grouped.items()):
                    groups.append((f"{name}: {label}", year, band, cases))
        done = boot.analyse(groups, resamples=args.resamples, seed=args.seed)
        lines = [f"MUF of the path: {muf}" + (f", longest hop limited to {cap:,.0f} km" if cap else ""),
                 *([f"of those, with the ionosonde's own foF2 and M(3000)F2 as well, and scored here: {hours:,d}"] if args.own else []),
             f"separation (AUC) with 95 % intervals from {args.resamples:,d} resamples of whole days (seed {args.seed})",
                 "a row marked - has fewer than 20 hours heard or not heard and is left out of the pooled figures"]
        for subset, title in (("all", "all the testable hours"), ("edge", "hours on the edge (median MUF within 15 % of the band)")):
            lines += ["", f"== {title}"]
            last = None
            for row in done["rows"]:
                if row["subset"] != subset:
                    continue
                if row["label"] != last:
                    last = row["label"]
                    lines += ["", f"  {last}", "    year band   hours  heard    " + "   ".join(f"{name:^22s}" for name in boot.SCORES)]
                lines.append(f"  {' ' if row['usable'] else '-'} {row['year']} {row['band']:4s} {row['hours']:6,d} {row['heard']:6,d}    "
                             + "   ".join(cell(v) for v in row["auc"]))
            lines += ["", f"  differences, {title}; * when the interval leaves zero out"]
            last = None
            for row in done["rows"]:
                if row["subset"] != subset:
                    continue
                if row["label"] != last:
                    last = row["label"]
                    lines += ["", f"  {last}", "    year band    " + "   ".join(f"{name:^25s}" for name, _, _ in boot.DIFFERENCES)]
                lines.append(f"  {' ' if row['usable'] else '-'} {row['year']} {row['band']:4s}   " + "   ".join(signed(v) for v in row["diff"]))
            lines += ["", f"  mean difference over the usable rows, {title}",
                      "    scope      rows    " + "   ".join(f"{name:^25s}" for name, _, _ in boot.DIFFERENCES)]
            for entry in done["pooled"]:
                if entry["subset"] == subset:
                    lines.append(f"    {str(entry['scope']):9s} {entry['rows']:5d}    " + "   ".join(signed(v) for v in entry["diff"]))
            lines += ["", f"  mean separation over the usable rows, {title}",
                      "    scope      rows    " + "   ".join(f"{name:^9s}" for name in boot.SCORES)]
            for entry in done["pooled"]:
                if entry["subset"] == subset:
                    lines.append(f"    {str(entry['scope']):9s} {entry['rows']:5d}    " + "   ".join(f"{v:9.3f}" for v in entry["auc"]))
        body = "\n".join(line.rstrip() for line in lines) + "\n"
        if args.save:
            target = Path(args.save) / f"pilot-ci-{text.replace('@', '-')}.txt"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(body)
            print(f"{text}: written to {target}", file=sys.stderr, flush=True)
            print(f"\n{text}")
            print("\n".join(body.splitlines()[-22:]))
        else:
            print(body)


def cmd_pilot_misses(args):
    import duckdb

    from . import geo, pilot, solar

    ig12 = {key: value[0] for key, value in solar.read_ig_rz(paths.OUT / solar.IG_RZ).items()}
    all_years = [row[0] for row in duckdb.sql(f"SELECT DISTINCT year(day) FROM '{SPOTS}' ORDER BY 1").fetchall()]
    print(f"MUF of the path: {args.muf}; closed: the median MUF, the better of the two paths, below {args.below:.2f} of the band")
    print("by UTC hour: hours heard that were given as closed / hours heard")
    for name in args.paths:
        predicted = pilot.predict(name, args.years, median_file=Path(args.median), muf=args.muf, cap=args.dmax_cap)
        print(f"\n{name}")
        for way in (geo.SHORT, geo.LONG):
            points = ", ".join(f"{lat:+.1f} {lon:+.1f}" for lat, lon in predicted[way]["points"])
            hops = ", ".join(f"{n} hops {share:.0%}" for n, share in sorted(predicted[way].get("hops", {}).items()))
            print(f"  {way:5s} way {predicted[way]['length']:6,.0f} km; usual control points {points}; {hops}")
        for label, grouped in pilot.scored_cases(name, args.years, SPOTS, ig12, all_years, Path(args.median),
                                                 muf=args.muf, cap=args.dmax_cap):
            print(f"\n  {label}")
            print("    year band  " + " ".join(f"{hour:>7d}" for hour in range(24)) + "     total")
            for (year, band), cases in sorted(grouped.items()):
                heard, closed = [0] * 24, [0] * 24
                for case in cases:
                    if case[1]:
                        heard[case[6]] += 1
                        closed[case[6]] += case[2] < args.below
                cells = " ".join(f"{c:>3d}/{h:<3d}" if h else "   .   " for c, h in zip(closed, heard))
                print(f"    {year} {band:4s} {cells}   {sum(closed):,d}/{sum(heard):,d}")


def cmd_beacons(args):
    from . import beacons

    archive = paths.archive(args.archive)
    started = time.perf_counter()
    print("year   hours heard   beacon spots   days on the air (all beacons)   skimmer hours")

    def report(year, rows, spots, days, hours):
        print(f"{year}  {rows:12,d}  {spots:13,d}  {days:30,d}  {hours:14,d}   {time.perf_counter() - started:.0f} s", flush=True)

    done = beacons.build(archive, paths.OUT / "beacons", args.years, report=report, memory=args.memory)
    if not done:
        raise SystemExit("none of those years is in the archive")


def cmd_beacon_pairs(args):
    from . import beacons

    rows = beacons.pairs(paths.OUT / "beacons", args.years, every=args.every)
    left = [f"{name} ({why})" for name, (_, _, why) in beacons.BEACONS.items() if why and not args.every]
    if left:
        print("left out: " + "; ".join(left))
    least = args.least
    print(f"a pair is a beacon and a skimmer on a band in a year; usable: at least {least} hours heard and {least} not heard")
    print("\nyear band   pairs  usable  usable beyond 4000 km   their testable hours   heard   skimmers  beacons")
    for year in args.years:
        for band in ("15m", "10m"):
            some = [r for r in rows if r[4] == year and r[3] == band]
            usable = [r for r in some if r[7] >= least and r[6] - r[7] >= least]
            far = [r for r in usable if r[5] > 4000]
            hours, heard = sum(r[6] for r in far), sum(r[7] for r in far)
            print(f"{year} {band:4s} {len(some):7,d} {len(usable):7,d} {len(far):22,d} {hours:22,d} {heard / hours if hours else 0:7.1%}"
                  f" {len({r[1] for r in far}):10,d} {len({r[0] for r in far}):8,d}")
    print("\nusable pairs beyond 4000 km by beacon (15m / 10m), and by distance")
    print("beacon   place                      " + "   ".join(f"{year:>9d}" for year in args.years))
    for name in beacons.used(args.every):
        cells = []
        for year in args.years:
            n = [sum(1 for r in rows if r[0] == name and r[4] == year and r[3] == band and r[5] > 4000
                     and r[7] >= least and r[6] - r[7] >= least) for band in ("15m", "10m")]
            cells.append(f"{n[0]:4d}/{n[1]:<4d}")
        print(f"{name:8s} {beacons.BEACONS[name][0]:26s} " + "   ".join(cells))
    edges = (0, 2000, 4000, 7000, 10000, 13000, 16000, 20100)
    print("km               " + "   ".join(f"{year:>9d}" for year in args.years))
    for low, high in zip(edges, edges[1:]):
        cells = []
        for year in args.years:
            n = [sum(1 for r in rows if r[4] == year and r[3] == band and low < r[5] <= high
                     and r[7] >= least and r[6] - r[7] >= least) for band in ("15m", "10m")]
            cells.append(f"{n[0]:4d}/{n[1]:<4d}")
        print(f"{low:6,d}-{high:<6,d}    " + "   ".join(cells))


def cmd_beacon_ci(args):
    import numpy as np

    from . import beacons, boot, pilot

    names, differences = ("median", "TEC"), (("TEC - median", 1, 0),)
    past = None
    if args.history:
        import duckdb

        from . import solar

        if args.heard != "beacon":
            raise SystemExit("--history goes with the beacon as what is heard")
        names, differences = boot.SCORES, boot.DIFFERENCES
        ig12 = {key: value[0] for key, value in solar.read_ig_rz(paths.OUT / solar.IG_RZ).items()}

        def told(done, total):
            if done % 50 == 0 or done == total:
                print(f"\rhistory: {done}/{total} paths   ", end="", file=sys.stderr, flush=True)

        past = beacons.history_scores(paths.OUT / "beacons", range(2009, 2031), args.years, ig12, report=told)
        print(file=sys.stderr)
    sky = pilot.Ionosphere(args.years, median_file=Path(args.median))
    print("tables of the ionosphere read", file=sys.stderr, flush=True)

    def cell(value):
        point, low, high = value
        return f"{point:6.3f} [{low:5.3f}, {high:5.3f}]" if point == point else "     -                "

    def signed(value):
        point, low, high = value
        mark = "*" if low == low and (low > 0 or high < 0) else " "
        return f"{point:+6.3f} [{low:+6.3f}, {high:+6.3f}]{mark}" if point == point else "      -                  "

    for text in args.muf:
        muf, cap = _muf_choice(text)

        def report(done, total):
            if done % 50 == 0 or done == total:
                print(f"\r{text}: {done}/{total} pairs   ", end="", file=sys.stderr, flush=True)

        scored = beacons.groups(paths.OUT / "beacons", args.years, sky, muf, cap, every=args.every, report=report,
                                heard_by=args.heard, past=past)
        print(file=sys.stderr)
        done = boot.analyse([g[:5] for g in scored], resamples=args.resamples, seed=args.seed, names=names,
                            differences=differences)
        what = {"beacon": "the skimmer reported the beacon",
                "stations": f"the skimmer reported some station within {beacons.NEAR_KM:,.0f} km of the beacon",
                "either": f"the skimmer reported the beacon or some station within {beacons.NEAR_KM:,.0f} km of it"}[args.heard]
        lines = ["NCDXF beacons heard at skimmers; a pair is a beacon, a skimmer, a band and a year",
                 f"heard: {what}; the pairs and their testable hours are those of the beacon",
                 f"MUF of the path: {muf}" + (f", longest hop limited to {cap:,.0f} km" if cap else ""),
                 *([f"of those, with the ionosonde's own foF2 and M(3000)F2 as well, and scored here: {hours:,d}"] if args.own else []),
             f"separation (AUC) with 95 % intervals from {args.resamples:,d} resamples of whole days (seed {args.seed})",
                 "a row marked - has fewer than 20 hours heard or not heard and is left out of the pooled figures"]
        for subset, title in (("all", "all the testable hours"), ("edge", "hours on the edge (median MUF within 15 % of the band)")):
            lines += ["", f"== {title}", "",
                      "  mean over the usable pairs; * when the interval of the difference leaves zero out",
                      f"    {'pairs of':40s} pairs   " + "  ".join(f"{name:>8s}" for name in names) + "     "
                      + "   ".join(f"{name:^25s}" for name, _, _ in differences)]
            for entry in done["pooled"]:
                if entry["subset"] == subset:
                    lines.append(f"    {str(entry['scope']):40s} {entry['rows']:5d}   " + "  ".join(f"{v:8.3f}" for v in entry["auc"])
                                 + "     " + "   ".join(signed(v) for v in entry["diff"]))
            some = [row for row in done["rows"] if row["subset"] == subset and row["usable"]]
            lines.append("")
            for k, (name, _, _) in enumerate(differences):
                clear = [row["diff"][k] for row in some]
                lines.append(f"  pairs in which the difference is clear, {name}: {sum(1 for d in clear if d[1] > 0)} above zero, "
                             f"{sum(1 for d in clear if d[2] < 0)} below, of {len(clear)}")
            lines += ["", "    year band   hours  heard    " + "   ".join(f"{name:^22s}" for name in names) + "   "
                      + "   ".join(f"{name:^25s}" for name, _, _ in differences) + "  pair"]
            for row in done["rows"]:
                if row["subset"] == subset:
                    lines.append(f"  {' ' if row['usable'] else '-'} {row['year']} {row['band']:4s} {row['hours']:6,d} {row['heard']:6,d}    "
                                 + "   ".join(cell(v) for v in row["auc"]) + "   " + "   ".join(signed(v) for v in row["diff"])
                                 + "  " + row["label"])
        lines += ["", "== signal in the hours heard that the median MUF gave as closed (below 0.85 of the band) against the",
                  "   hours it gave as open (1.00 or more); pairs with at least 10 hours heard of each kind",
                  "   db: the median over the hour of what the skimmer reported; difference: closed minus open, in dB",
                  "   within thirds: the same difference among hours of similar occupation of the band at the skimmer",
                  "   reports: how many times the skimmer reported the beacon in an hour heard (it transmits 20 times an hour);",
                  "   unlike db, which only exists for what was decoded, this is not cut off at the threshold of the skimmer"]
        flank = beacons.flanks(scored)

        def spread(values):
            values = np.array([v for v in values if v == v])
            if not values.size:
                return "      -"
            low, mid, high = np.quantile(values, [0.25, 0.5, 0.75])
            return f"{mid:+5.1f} [{low:+5.1f}, {high:+5.1f}]  below zero in {np.mean(values < 0):4.0%} of {values.size}"

        lines += ["", f"    {'pairs':18s} {'difference: median [quartiles]':52s} within thirds of occupation"]
        for scope in ["all"] + sorted({(r[2], r[1]) for r in flank}):
            some = [r for r in flank if scope == "all" or (r[2], r[1]) == scope]
            name = "all" if scope == "all" else f"{scope[0]} {scope[1]}"
            lines.append(f"    {name:18s} {spread([r[5] for r in some]):52s} {spread([r[6] for r in some])}")
        if flank:
            lines += ["", f"    {'pairs':18s} reports in an hour heard, mean over pairs: closed, open; closed over open: median [quartiles]; db closed, open"]
            for scope in ["all"] + sorted({(r[2], r[1]) for r in flank}):
                some = [r for r in flank if scope == "all" or (r[2], r[1]) == scope]
                name = "all" if scope == "all" else f"{scope[0]} {scope[1]}"
                low, mid, high = np.quantile([r[9] / r[10] for r in some], [0.25, 0.5, 0.75])
                lines.append(f"    {name:18s} {np.mean([r[9] for r in some]):5.2f}  {np.mean([r[10] for r in some]):5.2f}    "
                             f"{mid:4.2f} [{low:4.2f}, {high:4.2f}]  below one in {np.mean([r[9] < r[10] for r in some]):4.0%} of {len(some)}"
                             f"    {np.median([r[11] for r in some]):4.1f}  {np.median([r[12] for r in some]):4.1f}")
            lines += ["", f"    stations reported by the skimmer in the hour, median over pairs: closed hours "
                          f"{np.median([r[7] for r in flank]):.0f}, open hours {np.median([r[8] for r in flank]):.0f}",
                      "", "    closed   open   difference  within thirds  stations closed/open  reports closed/open  pair"]
            for r in flank:
                lines.append(f"    {r[3]:6,d} {r[4]:6,d}   {r[5]:+9.1f}  {r[6]:+13.1f}  {r[7]:9.0f}/{r[8]:<9.0f}  {r[9]:8.2f}/{r[10]:<8.2f}  {r[1]} {r[2]} {r[0]}")
        body = "\n".join(line.rstrip() for line in lines) + "\n"
        target = Path(args.save) / (f"beacon-ci-{text.replace('@', '-')}" + ("" if args.heard == "beacon" else f"-{args.heard}")
                                    + ("-history" if args.history else "") + ".txt")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body)
        print(f"{text}: written to {target}", file=sys.stderr, flush=True)
        shown, skip = [], False
        for line in body.splitlines():          # everything but the long lists pair by pair
            if line.startswith("    year band") or line.startswith("    closed   open"):
                skip = True
            elif line.startswith("==") or line.startswith("    stations reported"):
                skip = False
            if not skip:
                shown.append(line)
        print("\n".join(shown))
        print()


def cmd_beacon_recovered(args):
    from . import beacons, pilot

    muf, cap = _muf_choice(args.muf)
    sky = pilot.Ionosphere(args.years, median_file=Path(args.median))

    def report(done, total):
        if done % 50 == 0 or done == total:
            print(f"\r{done}/{total} pairs   ", end="", file=sys.stderr, flush=True)

    scored = beacons.groups(paths.OUT / "beacons", args.years, sky, muf, cap, report=report)
    print(file=sys.stderr)
    rows = beacons.recovered(scored, args.below)
    print("NCDXF beacons heard at skimmers; hours summed over the usable pairs")
    print(f"MUF of the path: {muf}" + (f", longest hop limited to {cap:,.0f} km" if cap else "")
          + f"; closed: MUF below {args.below:.2f} of the band")
    print("\nhours the median gave as closed: how many the TEC correction no longer gives as closed")
    print("                       heard                             not heard")
    print("  pairs            hours     moved    share        hours     moved    share    ratio of the shares")
    scopes = ["all"] + sorted({(r[2], r[1]) for r in rows})

    def table(first, title=None):
        for scope in scopes:
            some = [r for r in rows if scope == "all" or (r[2], r[1]) == scope]
            a, b, c, d = (sum(r[first + k] for r in some) for k in range(4))
            name = "all" if scope == "all" else f"{scope[0]} {scope[1]}"
            one, two = (b / a if a else float("nan")), (d / c if c else float("nan"))
            print(f"  {name:10s} {a:11,d} {b:9,d} {one:8.1%}  {c:11,d} {d:9,d} {two:8.1%}    {one / two if two else float('nan'):6.2f}")

    table(3)
    print("\nhours the median did not give as closed: how many the TEC correction gives as closed")
    print("                       heard                             not heard")
    print("  pairs            hours     moved    share        hours     moved    share    ratio of the shares")
    table(7)


def cmd_sonde_transfer(args):
    import numpy as np

    from . import solar, sondes, tecgrid

    indices = solar.read_ig_rz(paths.OUT / solar.IG_RZ)
    tec = dict(np.load(tecgrid.TARGET))
    cache, rows = {}, []
    for year in args.years:
        for month in args.months:
            if (year, month) not in indices:
                continue
            got = {code: sondes.station_month(code, year, month, tec, cache, indices[(year, month)][0]) for code in args.stations}
            got = {code: value for code, value in got.items() if value is not None}
            for here in got:
                for there in got:
                    if here != there:
                        r = sondes.transfer(got[here], got[there])
                        if r is not None:
                            rows.append((year, month, here, there, got[here]["station"], got[there]["station"], r))
    keys = ("map", "map_tec", "map_sonde", "own", "own_tec", "own_sonde")

    def together(some):
        n = sum(r["hours"] for *_, r in some)
        return n, [(sum(r[key] ** 2 * r["hours"] for *_, r in some) / n) ** 0.5 for key in keys]

    print("foF2 at one ionosonde predicted from another one in the same UTC hour, against the TEC correction")
    print("root mean square error in MHz over the same hours; each pair of stations counts in both directions")
    print("  map: median of the maps       +TEC: times the TEC factor at the station")
    print("  +sonde: times foF2 measured over the median at the other station")
    print("  own: the station's own median of the month, in place of that of the maps")
    head = "    map  map+TEC  map+sonde      own  own+TEC  own+sonde"
    edges = (0, 1500, 3000, 5000, 8000, 20100)
    for title, pick in [("all years", lambda y: True)] + [(str(year), lambda y, year=year: y == year) for year in args.years]:
        print(f"\n  {title}\n  distance to the other station   pairs    hours" + head)
        for low, high in zip(edges, edges[1:]):
            some = [row for row in rows if pick(row[0]) and low < row[6]["km"] <= high]
            if not some:
                continue
            n, e = together(some)
            print(f"  {low:6,d} to {high:6,d} km          {len(some):5d} {n:8,d}  " + "  ".join(f"{v:7.2f}" for v in e))
    print("\n  by pair of stations, all months together, nearest first (predicted <- from)")
    print("       km    hours" + head + "   predicted <- from")
    pairs = sorted({(row[2], row[3]) for row in rows}, key=lambda p: next(r[6]["km"] for r in rows if (r[2], r[3]) == p))
    for here, there in pairs:
        some = [row for row in rows if (row[2], row[3]) == (here, there)]
        n, e = together(some)
        a, b = some[0][4], some[0][5]
        print(f"  {some[0][6]['km']:7,.0f} {n:8,d}  " + "  ".join(f"{v:7.2f}" for v in e)
              + f"   {a['name'][:16]} ({a['lat']:+.0f}) <- {b['name'][:16]} ({b['lat']:+.0f})")


def cmd_beacon_near(args):
    from . import beacons

    archive = paths.archive(args.archive)
    if not PLACES.is_file():
        raise SystemExit(f"no {PLACES}: python -m mufval.cli places")
    started = time.perf_counter()
    print(f"stations within {beacons.NEAR_KM:,.0f} km of a beacon, by skimmer and hour")
    print("year           rows          spots")

    def report(year, rows, spots):
        print(f"{year}  {rows:13,d}  {spots:13,d}   {time.perf_counter() - started:.0f} s", flush=True)

    if not beacons.build_near(archive, PLACES, paths.OUT / "beacons", args.years, report=report, memory=args.memory):
        raise SystemExit("none of those years is in the archive")


def cmd_beacon_activity(args):
    from . import beacons

    rows = beacons.activity(paths.OUT / "beacons", args.years, cw_only=args.cw)
    print("NCDXF beacons and the stations near them, heard by the same skimmer in the same hour, over the testable")
    print(f"hours of the usable pairs beyond 4,000 km; near: within {beacons.NEAR_KM:,.0f} km of the beacon"
          + ("; stations in CW only" if args.cw else ""))
    print("  given the beacon: of the hours in which the beacon was heard, the share with some station heard")
    print("  given stations:   of the hours in which some station was heard, the share with the beacon heard")
    head = "       hours  beacon  stations  either   given the beacon   given stations   neither beacon nor stations"

    def line(name, some):
        n, b, s, both = (sum(r[k] for r in some) for k in (5, 6, 7, 8))
        if not n:
            return
        either = b + s - both
        print(f"  {name:24s} {n:10,d} {b / n:7.1%} {s / n:9.1%} {either / n:7.1%} "
              f"{both / b if b else float('nan'):18.1%} {both / s if s else float('nan'):16.1%} {1 - either / n:14.1%}")

    print("\n  " + f"{'':24s}" + head)
    line("all", rows)
    for year in args.years:
        for band in ("15m", "10m"):
            line(f"{band} {year}", [r for r in rows if r[2] == year and r[1] == band])
    print("\n  by day of the week (UTC)")
    line("Monday to Friday", [r for r in rows if not r[3]])
    line("Saturday and Sunday", [r for r in rows if r[3]])
    print("\n  by local solar time at the beacon")
    for block, name in enumerate(("00 to 06", "06 to 12", "12 to 18", "18 to 24")):
        line(name, [r for r in rows if r[4] == block])
        line(name + ", weekend", [r for r in rows if r[4] == block and r[3]])
    print("\n  by beacon")
    for name in beacons.used():
        line(f"{name} {beacons.BEACONS[name][0][:15]}", [r for r in rows if r[0] == name])
    print("\n  by beacon, Saturday and Sunday over Monday to Friday: the share with stations given the beacon")
    for name in beacons.used():
        cells = []
        for weekend in (False, True):
            some = [r for r in rows if r[0] == name and r[3] == weekend]
            b, both = sum(r[6] for r in some), sum(r[8] for r in some)
            cells.append(both / b if b else float("nan"))
        print(f"  {name:8s} weekdays {cells[0]:6.1%}   weekend {cells[1]:6.1%}")


def cmd_data_base(args):
    from . import dataset

    archive = paths.archive(args.archive)
    if not PLACES.is_file():
        raise SystemExit(f"no {PLACES}: python -m mufval.cli places")
    started = time.perf_counter()
    totals = {}
    print(f"{dataset.FOLDER}/beacons/<year>-<band>.parquet")
    print("year band     rows    reports  beacons")

    def told(year, band, rows, reports, heard):
        print(f"{year} {band:4s} {rows:8,d} {int(reports):10,d} {heard:8d}   {time.perf_counter() - started:5.0f} s", flush=True)

    dataset.build_beacons(archive, args.years, report=told, memory=args.memory, force=args.force)
    print(f"\n{dataset.FOLDER}/stations/<year>-<band>.parquet")
    print("year band         rows         spots   with a place      MB")

    def report(year, band, rows, spots, placed, size):
        for key, value in (("rows", rows), ("spots", spots), ("placed", placed), ("size", size)):
            totals[key] = totals.get(key, 0) + value
            totals[(band, key)] = totals.get((band, key), 0) + value
        print(f"{year} {band:4s} {rows:12,d} {spots:13,d} {placed / max(spots, 1):14.1%} {size:7,.0f}   "
              f"{time.perf_counter() - started:5.0f} s", flush=True)

    dataset.build_stations(archive, PLACES, args.years, bands=args.bands, report=report, memory=args.memory, force=args.force)
    print(f"\n{dataset.FOLDER}/crowd/<year>-<band>.parquet: {sum(r[2] for r in dataset.build_crowd(archive, args.years, memory=args.memory, force=args.force)):,d} rows")
    print("\nby band, all the years")
    for band in args.bands:
        if (band, "rows") in totals:
            print(f"     {band:4s} {totals[(band, 'rows')]:12,d} {totals[(band, 'spots')]:13,d} "
                  f"{totals[(band, 'placed')] / max(totals[(band, 'spots')], 1):14.1%} {totals[(band, 'size')]:7,.0f}")
    if totals:
        print(f"     all  {totals['rows']:12,d} {totals['spots']:13,d} {totals['placed'] / max(totals['spots'], 1):14.1%} {totals['size']:7,.0f}")


def cmd_data_hours(args):
    from . import hours, solar

    if not args.no_fetch:
        hours.fetch(args.years)
    share = hours.build(args.years, paths.OUT / solar.IG_RZ)
    print(f"\n{hours.TARGET}: hours with a value, {min(args.years)} to {max(args.years)}")
    for name, value in share.items():
        print(f"  {name:20s} {value:6.1%}")


def cmd_data_cases(args):
    from . import dataset

    started = time.perf_counter()
    print(f"{dataset.FOLDER}/paths.parquet: {dataset.build_paths(memory=args.memory):,d} pairs of beacon and locator")
    print(f"{dataset.FOLDER}/cases/<year>-<band>.parquet")
    print("year band         rows      MB")
    total = [0, 0.0]

    def report(year, band, rows, size):
        total[0] += rows
        total[1] += size
        print(f"{year} {band:4s} {rows:12,d} {size:7,.0f}   {time.perf_counter() - started:5.0f} s", flush=True)

    dataset.build_cases(args.years, report=report, memory=args.memory, force=args.force)
    print(f"     all  {total[0]:12,d} {total[1]:7,.0f}")


def cmd_q(args):
    from . import dataset

    con = dataset.connect(memory=args.memory)
    text = Path(args.sql).read_text() if args.sql.endswith(".sql") and Path(args.sql).is_file() else args.sql
    con.sql(text).show(max_rows=args.rows, max_width=args.width)


def cmd_data_predictions(args):
    from . import dataset, tecgrid

    started = time.perf_counter()
    yearly = tecgrid.yearly_folder(args.product)
    if not args.no_tec:
        print(f"{yearly}/<year>.npz")
        for year in args.years:
            if (yearly / f"{year}.npz").is_file() and not args.force:
                continue
            got = tecgrid.build_year(year, product=args.product, workers=args.workers)
            if got["days"]:
                print(f"  {year}: {got['days']} of {got['of']} days, {len(got['bad'])} unreadable   {time.perf_counter() - started:5.0f} s", flush=True)
    if args.product != "uqrg":
        return
    print(f"{dataset.FOLDER}/predictions/<year>-<part>.parquet")

    def report(year, pairs, rows, total=None):
        if pairs is None:
            print(f"  {year}: already there, {rows:,d} rows")
        else:
            print(f"\r  {year}: {pairs:,d}/{total:,d} pairs, {rows:,d} rows   {time.perf_counter() - started:5.0f} s   ",
                  end="\n" if pairs == total else "", flush=True)

    dataset.build_predictions(args.years, Path(args.median), report=report, memory=args.memory, force=args.force)


def cmd_sonde_cover(args):
    from . import beacons, dataset, sondes

    stations = sondes.catalog(args.years, args.month)
    print(f"ionosondes with data in month {args.month} of some of the years (foF2 values kept, by year)")
    for code, name, lat, lon, counts in sorted(stations, key=lambda r: -r[2]):
        print(f"  {code}  {name[:22]:22s} {lat:+6.1f} {lon:+7.1f}   " + "  ".join(f"{year}: {counts.get(year, 0):5d}" for year in args.years))
    con = dataset.connect()
    names = ", ".join(f"'{name}'" for name in beacons.used())
    print(f"\npairs of beacon and locator with the beacon heard in at least {args.least} hours of the year, on any band,")
    print(f"by hops of {args.hop:,.0f} km at most and by how many of the points of reflection that matter have an")
    print("ionosonde within the distance; one hop: the middle; two or three: the first and the last")
    for year in args.years:
        got = con.sql(f"""
            SELECT beacon, de_grid, count(*) FILTER (WHERE heard) AS heard FROM cases
            WHERE year(day) = {year} AND beacon IN ({names}) GROUP BY ALL HAVING count(*) FILTER (WHERE heard) >= {args.least}
        """).fetchall()
        rows = sondes.cover([(b, g, beacons.place(b), h) for b, g, h in got], stations, year, args.hop)
        rows = [r for r in rows if r[3] <= 3]
        print(f"\n  {year}: {len(rows):,d} pairs of up to three hops")
        print("    within     hops   pairs    none covered     one      both (or the one)     hours heard with all covered")
        for radius in args.radius:
            for hops in (1, 2, 3):
                some = [r for r in rows if r[3] == hops]
                if not some:
                    continue
                covered = [sum(1 for d, _ in r[5] if d <= radius) for r in some]
                full = [r for r, n in zip(some, covered) if n == len(r[5])]
                one = sum(1 for r, n in zip(some, covered) if 0 < n < len(r[5]))
                print(f"    {radius:5,.0f} km   {hops}   {len(some):6,d}   {sum(1 for n in covered if n == 0):10,d}   {one:7,d}   {len(full):10,d}   {sum(r[4] for r in full):26,d}")
        radius = args.radius[0]
        used = {}
        for r in rows:
            for d, code in r[5]:
                if d <= radius:
                    used[code] = used.get(code, 0) + 1
        print(f"    ionosondes within {radius:,.0f} km of a point, by pairs: " + ", ".join(f"{code} {n}" for code, n in sorted(used.items(), key=lambda kv: -kv[1])[:20]))


def cmd_data_sondes(args):
    from . import dataset

    started = time.perf_counter()

    def told(done, total, stations):
        print(f"\r  {done}/{total} folders, {stations} stations with data   {time.perf_counter() - started:5.0f} s   ", end="", flush=True)

    if args.whole:
        def each(done, total, code, soundings, aside):
            print(f"\r  {done}/{total}  {code}: {soundings:,d} soundings, {aside:,d} set aside   {time.perf_counter() - started:5.0f} s   ", end="", flush=True)

        stations, rows, soundings, aside = dataset.build_sonde_muf(Path(args.whole).expanduser(), report=each, memory=args.memory)
        print(f"\r{dataset.FOLDER}/sonde_muf.parquet: {stations} stations, {rows:,d} hours, {soundings:,d} soundings that pass the score, "
              f"{aside:,d} of them set aside as failed scalings ({aside / max(soundings, 1):.2%})")
        args.force = True
    if args.force or not (dataset.FOLDER / "sondes.parquet").is_file():
        stations, rows = dataset.build_sondes(report=told)
        print(f"\r{dataset.FOLDER}/sondes.parquet: {stations} stations, {rows:,d} hours with foF2" + " " * 30)
    table = "sonde_predictions" if args.product == "uqrg" else f"sonde_predictions_{args.product}"
    print(f"{dataset.FOLDER}/{table}/<year>.parquet")

    def report(year, pairs, rows, total=None):
        if pairs is None:
            print(f"  {year}: already there, {rows:,d} rows")
        elif rows is None:
            print(f"\r  {year}: {pairs:,d}/{total:,d} pairs   {time.perf_counter() - started:5.0f} s   ", end="", flush=True)
        else:
            print(f"\r  {year}: {pairs:,d} pairs, {rows:,d} rows   {time.perf_counter() - started:5.0f} s   ", flush=True)

    dataset.build_sonde_predictions(args.years, Path(args.median), report=report, memory=args.memory, force=args.force,
                                    product=args.product)


def cmd_sonde_ci(args):
    import datetime as dt
    import numpy as np

    from . import boot, dataset

    rt = args.product
    if args.rt_only and not rt:
        raise SystemExit("--rt-only needs --product")
    if args.rt_only and args.carried:
        raise SystemExit("--rt-only does not go with --carried")
    if args.rt_only and args.own:
        raise SystemExit("--rt-only does not go with --own")
    if args.rt_only and args.fallback:
        raise SystemExit("--rt-only does not go with --fallback")
    con = dataset.connect(folder=Path(args.data), memory=args.memory)
    heard = {"beacon": "c.heard", "stations": f"c.near{args.near}_stations > 0",
             "either": f"(c.heard OR c.near{args.near}_stations > 0)"}[args.heard]
    if args.rt_only:
        names = ("median", "TEC real time", "ionosonde")
        kinds = ("med", "rt", "snd")
        differences = (("TEC real time - median", 1, 0), ("ionosonde - median", 2, 0), ("ionosonde - TEC real time", 2, 1))
        extra = ""
    else:
        names = ("median", "TEC", "ionosonde")
        differences = (("TEC - median", 1, 0), ("ionosonde - median", 2, 0), ("ionosonde - TEC", 2, 1))
        kinds = ("med", "tec", "snd")
        if args.own:
            names += ("clean", "own M")
            differences = (("TEC - median", 1, 0), ("ionosonde - TEC", 2, 1), ("clean - ionosonde", 3, 2), ("own M - clean", 4, 3))
            kinds += ("cln", "own")
        extra = " AND p.muf_cln IS NOT NULL AND p.muf_own IS NOT NULL" if args.own else ""
        if args.carried:
            names += ("carried", "by TEC")
            differences = (("TEC - median", 1, 0), ("ionosonde - TEC", 2, 1), ("carried - ionosonde", 3, 2), ("by TEC - carried", 4, 3))
            kinds += ("trn", "ttr")
            extra = " AND p.muf_trn IS NOT NULL AND p.muf_ttr IS NOT NULL"
    rt_start = rt_end = missing_days = None
    if rt:
        if not args.rt_only:
            rt_index = len(kinds)
            names += ("TEC real time",)
            kinds += ("rt",)
            differences = differences + (("TEC real time - TEC", rt_index, 1), ("TEC real time - median", rt_index, 0))
            if args.carried:
                ttr_index = kinds.index("ttr")
                names += ("by TEC real time",)
                kinds += ("ttr_rt",)
                differences = differences + (("by TEC real time - by TEC", len(kinds) - 1, ttr_index),)
        join_rt = (f"JOIN sonde_predictions_{rt} u ON u.beacon = c.beacon AND u.de_grid = c.de_grid "
                   f"AND u.day = c.day AND u.utc_hour = c.utc_hour")
        rt_value = "coalesce(u.muf_tec, p.muf_med)" if (args.fallback and not args.rt_only) else "u.muf_tec"
        bounds = con.sql(f"SELECT min(day), max(day) FROM sonde_predictions_{rt} WHERE muf_tec IS NOT NULL").fetchall()
        if not bounds or bounds[0][0] is None:
            raise SystemExit(f"sonde_predictions_{rt} has no values yet: python -m mufval.cli data-sondes --product {rt}")
        rt_start, rt_end = bounds[0]
        rt_where = f" AND c.day >= DATE '{rt_start}' AND c.day <= DATE '{rt_end}'"
        if args.rt_only:
            rt_where += " AND u.muf_tec IS NOT NULL"
        elif not args.fallback:
            rt_where += " AND u.muf_ttr IS NOT NULL" if args.carried else " AND u.muf_tec IS NOT NULL"
        present = {row[0] for row in con.sql(f"SELECT DISTINCT day FROM sonde_predictions_{rt} WHERE muf_tec IS NOT NULL").fetchall()}
        missing_days = [rt_start + dt.timedelta(days=k) for k in range((rt_end - rt_start).days + 1)
                        if rt_start + dt.timedelta(days=k) not in present]
    else:
        rt_index = 0
        join_rt = rt_value = rt_where = ""

    def score_expr(kind):
        if kind == "rt":
            return f"{rt_value} AS muf_rt"
        if kind == "ttr_rt":
            value = "coalesce(u.muf_ttr, p.muf_trn)" if args.fallback else "u.muf_ttr"
            return f"{value} AS muf_ttr_rt"
        return f"p.muf_{kind}"

    edge_on = {"median": (0,), "mean": (0, 1, 2), "observed": (0,)}[args.edge]
    mhz = {band: khz / 1000.0 for band, khz in dataset.BEACON_KHZ.items()}
    steps = (250, 500, 750, 1000)
    groups, hours, lost = [], 0, [0, 0]
    rapid = "" if args.rt_only else " AND p.muf_tec IS NOT NULL"
    for year in args.years:
        base = f"""FROM cases c JOIN sonde_predictions p ON p.beacon = c.beacon AND p.de_grid = c.de_grid AND p.day = c.day AND p.utc_hour = c.utc_hour
                   {join_rt}
                   LEFT JOIN hours h ON h.day = c.day AND h.utc_hour = c.utc_hour
                   WHERE c.day BETWEEN DATE '{year}-01-01' AND DATE '{year}-12-31' AND p.day BETWEEN DATE '{year}-01-01' AND DATE '{year}-12-31'
                     AND c.bcn_skimmers_day > 0 AND p.muf_med IS NOT NULL{rapid}{rt_where} AND ({args.where})"""
        try:
            both = con.sql(f"SELECT count(*), count(p.muf_snd) {base}").fetchall()[0]
        except Exception as error:
            if "sonde_predictions" in str(error) or "does not exist" in str(error):
                raise SystemExit(f"{error}\nbuild the tables first: python -m mufval.cli data-sondes")
            raise
        lost[0] += both[0]
        lost[1] += both[1]
        scores = ", ".join(score_expr(kind) for kind in kinds)
        got = con.sql(f"""SELECT c.beacon, c.de, c.band, c.day, {heard} AS heard, {scores}, p.hops,
                                 greatest(p.sonde1_km, coalesce(p.sonde2_km, 0)) AS far,
                                 avg(({heard})::INT) OVER (PARTITION BY c.beacon, c.de, c.band, month(c.day), c.utc_hour) AS often
                          {base} AND p.muf_snd IS NOT NULL{extra} ORDER BY c.beacon, c.de, c.band""").fetchnumpy()
        if not got["day"].size:
            continue
        hours += got["day"].size
        key = np.char.add(np.char.add(got["beacon"].astype(str), " "), np.char.add(np.char.add(got["de"].astype(str), " "), got["band"].astype(str)))
        starts = np.flatnonzero(np.r_[True, key[1:] != key[:-1], True])
        for a, b in zip(starts[:-1], starts[1:]):
            band = str(got["band"][a])
            hops, far = int(got["hops"][a]), float(got["far"][a])
            step = next(s for s in steps if far <= s + 1e-6)
            plural = "s" if hops > 1 else ""
            tags = {f"{hops} hop{plural}, ionosonde within {s:,d} km of every point" for s in steps if far <= s}
            tags |= {f"band {band}", f"{hops} hop{plural}, farthest ionosonde {steps[steps.index(step) - 1] if step > 250 else 0:,d} to {step:,d} km away"}
            cases = {"day": got["day"][a:b], "heard": got["heard"][a:b],
                     "scores": [got[f"muf_{kind}"][a:b] / mhz[band] for kind in kinds]}
            if args.edge == "observed":
                cases["edge"] = (got["often"][a:b] >= args.often[0]) & (got["often"][a:b] <= args.often[1])
            groups.append((str(key[a]), year, band, cases, tags))
        print(f"\r{year}: {len(groups):,d} pairs so far   ", end="", file=sys.stderr, flush=True)
    print(file=sys.stderr)
    if not groups:
        raise SystemExit("no hours with the three predictions")
    done = boot.analyse(groups, resamples=args.resamples, seed=args.seed, names=names, differences=differences,
                        edge_on=edge_on, keep_samples=bool(rt))

    def signed(value):
        point, low, high = value
        mark = "*" if low == low and (low > 0 or high < 0) else " "
        return f"{point:+6.3f} [{low:+6.3f}, {high:+6.3f}]{mark}" if point == point else "      -                  "

    what = {"beacon": "the skimmer reported the beacon",
            "stations": f"the skimmer reported some station within {args.near:,d} km of the beacon",
            "either": f"the skimmer reported the beacon or some station within {args.near:,d} km of it"}[args.heard]
    tec_word = "the real-time TEC" if args.rt_only else "TEC"
    lines = [f"MUF of the path with foF2 from the monthly median, from the median corrected by {tec_word} and from the ionosonde",
             "near each point of reflection; a pair is a beacon, a skimmer, a band and a year",
             *(["carried: the foF2 of the ionosonde times the ratio of the monthly median at the point to that at the",
                "ionosonde; by TEC: the same with the medians corrected by TEC"] if args.carried else []),
             *(["clean: the ionosonde without the soundings set aside as failed scalings; own M: the same with the",
                "M(3000)F2 scaled by the ionosonde in place of that of the monthly median"] if args.own else []),
             f"heard: {what}",
             *([f"real-time TEC: {rt}, with the fallback to the median where it is missing"] if rt and args.fallback and not args.rt_only else []),
             *([f"real-time TEC: {rt}, only the hours where both products have a value"] if rt and not args.fallback and not args.rt_only else []),
             *([f"real-time TEC: {rt}, every hour where the real-time product has a value, whether the rapid one is there or not"] if rt and args.rt_only else []),
             f"hours: the skimmer reported something on the band, the beacon was reported by someone that day, and: {args.where}",
             f"only hours with the three predictions: {lost[1]:,d} of the {lost[0]:,d} with the first two have a sounding ({lost[1] / max(lost[0], 1):.1%})",
             *([f"of those, with the ionosonde's own foF2 and M(3000)F2 as well, and scored here: {hours:,d}"] if args.own else []),
             f"separation (AUC) with 95 % intervals from {args.resamples:,d} resamples of whole days (seed {args.seed})",
             "pairs with fewer than 20 hours heard or not heard are left out; * when the interval leaves zero out"]
    if rt:
        lines.append(f"real-time TEC {rt}: the hours run from {rt_start} to {rt_end}, the first and last day with a value")
        if missing_days:
            shown = ", ".join(str(d) for d in missing_days[:40])
            lines.append(f"{len(missing_days):,d} whole days missing between them (set against the server's list): {shown}"
                         + (" ..." if len(missing_days) > 40 else ""))
        else:
            lines.append("no whole day is missing between them")
        lines.append("the hours in doubt are those of the hours scored here, not the same hours as the table of section 6.2")
    by = {"median": "median MUF within 15 % of the band",
          "mean": "mean of the MUF with the median, with TEC and with the ionosonde within 15 % of the band",
          "observed": f"heard in {args.often[0]:.0%} to {args.often[1]:.0%} of the days of that month at that hour, for the pair and year"}[args.edge]
    for subset, title in (("all", "all the hours"), ("edge", f"hours on the edge ({by})")):
        lines += ["", f"== {title}", "",
                  f"    {'pairs of':58s} pairs   " + "  ".join(f"{name:>9s}" for name in names) + "     "
                  + "   ".join(f"{name:^25s}" for name, _, _ in differences)]
        for entry in done["pooled"]:
            if entry["subset"] == subset:
                lines.append(f"    {str(entry['scope']):58s} {entry['rows']:5d}   " + "  ".join(f"{v:9.3f}" for v in entry["auc"])
                             + "     " + "   ".join(signed(v) for v in entry["diff"]))
        some = [row for row in done["rows"] if row["subset"] == subset and row["usable"]]
        lines.append("")
        for k, (name, _, _) in enumerate(differences):
            clear = [row["diff"][k] for row in some]
            lines.append(f"  pairs in which the difference is clear, {name}: {sum(1 for d in clear if d[1] > 0)} above zero, "
                         f"{sum(1 for d in clear if d[2] < 0)} below, of {len(clear)}")
    if rt and not args.rt_only:
        i_tec = next(k for k, (name, _, _) in enumerate(differences) if name == "TEC - median")
        i_rt = next(k for k, (name, _, _) in enumerate(differences) if name == "TEC real time - median")
        for subset, label in (("all", "all the hours"), ("edge", "hours on the edge")):
            entry = next((e for e in done["pooled"] if e["subset"] == subset and e["scope"] == "all years"), None)
            if entry is None:
                continue
            num, den = entry["diff_samples"][i_rt], entry["diff_samples"][i_tec]
            with np.errstate(invalid="ignore", divide="ignore"):
                share_samples = np.where(den != 0, num / den, np.nan)
            point = entry["diff"][i_rt][0] / entry["diff"][i_tec][0] if entry["diff"][i_tec][0] else float("nan")
            low, high = boot.interval(share_samples)
            lines.append(f"\n  real-time TEC keeps {point:+.0%} of the gain of the rapid TEC over the median, {label}"
                         + (f" [{low:+.0%}, {high:+.0%}]" if low == low else ""))
    text = "\n".join(lines)
    print(text)
    if args.save:
        Path(args.save).parent.mkdir(parents=True, exist_ok=True)
        Path(args.save).write_text(text + "\n")


def cmd_long_ci(args):
    import numpy as np

    from . import boot, dataset

    con = dataset.connect(memory=args.memory)
    heard = {"beacon": "c.heard", "stations": f"c.near{args.near}_stations > 0",
             "either": f"(c.heard OR c.near{args.near}_stations > 0)"}[args.heard]
    mhz = "CASE c.band " + " ".join(f"WHEN '{band}' THEN {khz / 1000.0}" for band, khz in dataset.BEACON_KHZ.items()) + " END"
    groups, hours, positives = [], 0, 0
    for year in args.years:
        got = con.sql(f"""
            SELECT c.band, c.day, {heard} AS heard, p.muf_med_long / ({mhz}) AS med, p.muf_tec_long / ({mhz}) AS tec
            FROM cases c JOIN predictions p ON p.beacon = c.beacon AND p.de_grid = c.de_grid AND p.day = c.day AND p.utc_hour = c.utc_hour
                 JOIN paths w ON w.beacon = c.beacon AND w.de_grid = c.de_grid
            WHERE c.day BETWEEN DATE '{year}-01-01' AND DATE '{year}-12-31' AND p.day BETWEEN DATE '{year}-01-01' AND DATE '{year}-12-31'
              AND c.bcn_skimmers_day > 0 AND w.km >= {args.least_km} AND w.km < {args.most_km}
              AND p.muf_med_short < {args.closed} * ({mhz}) AND p.muf_tec_short < {args.closed} * ({mhz})
              AND p.muf_med_long IS NOT NULL AND p.muf_tec_long IS NOT NULL AND ({args.where})
            ORDER BY c.band""").fetchnumpy()
        if not got["day"].size:
            continue
        hours += got["day"].size
        positives += int(np.sum(got["heard"]))
        band = got["band"].astype(str)
        starts = np.flatnonzero(np.r_[True, band[1:] != band[:-1], True])
        for a, b in zip(starts[:-1], starts[1:]):
            groups.append((f"{band[a]} {year}", year, band[a], {"day": got["day"][a:b], "heard": got["heard"][a:b],
                           "scores": [np.asarray(got["med"][a:b], dtype=float), np.asarray(got["tec"][a:b], dtype=float)]},
                           {f"band {band[a]}"}))
        print(f"\r{year}: {hours:,d} hours so far   ", end="", file=sys.stderr, flush=True)
    print(file=sys.stderr)
    if not groups:
        raise SystemExit("no hours")
    names, differences = ("median", "TEC"), (("TEC - median", 1, 0),)
    done = boot.analyse(groups, resamples=args.resamples, seed=args.seed, names=names, differences=differences)

    def signed(value):
        point, low, high = value
        mark = "*" if low == low and (low > 0 or high < 0) else " "
        return f"{point:+6.3f} [{low:+6.3f}, {high:+6.3f}]{mark}" if point == point else "      -"

    what = {"beacon": "the skimmer reported the beacon",
            "stations": f"the skimmer reported some station within {args.near:,d} km of the beacon",
            "either": f"the skimmer reported the beacon or some station within {args.near:,d} km of it"}[args.heard]
    lines = ["MUF of the long path with foF2 from the monthly median and from the median corrected by TEC,",
             f"in the hours in which both give the short path as closed (its MUF below {args.closed:.2f} of the band)",
             f"paths of {args.least_km:,.0f} km or more and less than {args.most_km:,.0f} km by the short path",
             f"heard: {what}",
             f"hours: the skimmer reported something on the band, the beacon was reported by someone that day, and: {args.where}",
             f"{hours:,d} hours, {positives:,d} of them heard; all the pairs of a band and a year are scored together",
             f"separation (AUC) with 95 % intervals from {args.resamples:,d} resamples of whole days (seed {args.seed})",
             "a band and year with fewer than 20 hours heard or not heard is left out; * when the interval leaves zero out",
             "", f"    {'bands and years of':24s}  rows   " + "  ".join(f"{name:>8s}" for name in names) + "         TEC - median"]
    for entry in done["pooled"]:
        if entry["subset"] == "all":
            lines.append(f"    {str(entry['scope']):24s} {entry['rows']:5d}   " + "  ".join(f"{v:8.3f}" for v in entry["auc"]) + "     " + signed(entry["diff"][0]))
    lines += ["", "  each band and year (hours, heard, median, TEC, difference)"]
    for row in done["rows"]:
        if row["subset"] == "all" and row["usable"]:
            lines.append(f"    {row['label']:12s} {row['hours']:9,d} {row['heard']:7,d}   {row['auc'][0][0]:6.3f} {row['auc'][1][0]:6.3f}   {signed(row['diff'][0])}")
    text = "\n".join(lines)
    print(text)
    if args.save:
        Path(args.save).parent.mkdir(parents=True, exist_ok=True)
        Path(args.save).write_text(text + "\n")


def cmd_sonde_fetch(args):
    from . import giro

    if args.known:
        import json

        listed = paths.OUT / "kc2g-stations.json"
        codes = {s["station"]["code"] for s in json.loads(listed.read_text())} if listed.is_file() else set()
        args.stations = sorted(set(args.stations) | codes | set(giro.CANDIDATES))
    target = giro.folder_of(args.char)
    if args.char != "foF2" and not args.whole:
        raise SystemExit("--char goes with --whole")
    if args.whole:
        wanted = [(code, year, 0) for code in args.stations for year in args.years
                  if not args.measured or year in giro.years_with_data(code)]
        print(f"{len(wanted)} station-years wanted, one request for each, from {giro.URL}")
    else:
        wanted = [(code, year, month) for code in args.stations for year in args.years for month in args.months]
        print(f"{len(wanted)} station-months wanted, one request at a time, from {giro.URL}")
    counts, failed = {}, []
    for i, (code, year, month) in enumerate(wanted, 1):
        result = giro.fetch_year(code, year, target, char=args.char) if args.whole else giro.fetch_one(code, year, month)
        if result == giro.TOO_MANY:
            print(f"\nthe service answered 'too many requests' at {code} {year}: stopped; wait a good while and run it again with a longer --pause")
            break
        kind = result if result in ("have", "new", "empty") else "failed"
        counts[kind] = counts.get(kind, 0) + 1
        if kind == "failed":
            failed.append(f"{code} {year}-{month:02d} ({result})")
        print(f"\r{i}/{len(wanted)}  {code} {year}-{month:02d}: {kind}        ", end="", flush=True)
        if kind != "have":
            time.sleep(args.pause)
    print(f"\r{target}: already there {counts.get('have', 0)}, with data {counts.get('new', 0)}, "
          f"nothing at the service {counts.get('empty', 0)}, failed {counts.get('failed', 0)}" + " " * 20)
    for item in failed[:12]:
        print(f"  failed: {item}")
    if failed:
        print("  run it again to try the failed ones")
    print("  Data of GIRO (Reinisch and Galkin, 2011), licence CC BY-NC-SA 4.0; see mufval/giro.py")


def cmd_sonde_check(args):
    import numpy as np

    from . import giro, median, solar

    from . import median as _median
    _median.OFFSET = args.offset
    print(f"maps taken {args.offset * 60:.0f} minutes after the hour")
    indices = solar.read_ig_rz(paths.OUT / solar.IG_RZ)
    blocks = (("night", (22, 23, 0, 1, 2, 3, 4)), ("morning", (5, 6, 7, 8, 9)), ("midday", (10, 11, 12, 13, 14)),
              ("evening", (15, 16, 17, 18, 19, 20, 21)))
    print("monthly median foF2 of the maps over the one measured, by local solar time; 1.00 is agreement")
    print("  A: the maps at the IG12 of the month      B: the same with IG12 not taken below 0")
    print("  station                  lat    lon  month    IG12  hours " + "  ".join(f"{name:>7s} A    B " for name, _ in blocks))
    for code in args.stations:
        for year in args.years:
            for month in args.months:
                path = giro.file_of(code, year, month)
                if not path.is_file():
                    continue
                station, times, values = giro.read(path)
                if station is None or values.size == 0:
                    continue
                measured, days = giro.hourly_median(times, values)
                if np.isnan(measured).all():
                    continue
                ig12 = indices[(year, month)][0]
                lat, lon = np.array([station["lat"]]), np.array([station["lon"]])
                a = median.maps(year, month, ig12, lat, lon)[0][:, 0, 0]
                b = median.maps(year, month, ig12, lat, lon, floor=0.0)[0][:, 0, 0]
                local = (np.arange(24) + station["lon"] / 15.0) % 24
                cells = []
                for _, wanted in blocks:
                    pick = np.isin(np.floor(local).astype(int), wanted) & ~np.isnan(measured)
                    cells.append(f"{np.median(a[pick] / measured[pick]):8.2f} {np.median(b[pick] / measured[pick]):5.2f}"
                                 if pick.any() else "       -     -")
                print(f"  {code} {station['name'][:16]:16s} {station['lat']:+5.1f} {station['lon']:+6.1f}  {year}-{month:02d}"
                      f"  {ig12:6.1f}  {int((~np.isnan(measured)).sum()):5d} " + "  ".join(cells))


def cmd_sonde_daily(args):
    import numpy as np

    from . import solar, sondes, tecgrid

    from . import median as _median
    _median.OFFSET = args.offset
    print(f"maps taken {args.offset * 60:.0f} minutes after the hour")
    indices = solar.read_ig_rz(paths.OUT / solar.IG_RZ)
    tec = dict(np.load(tecgrid.TARGET))
    cache, rows = {}, []
    print("error of each prediction of foF2, hour by hour and day by day (root mean square, MHz)")
    print("  map: median of the maps   own: median of the station itself that month   +TEC: with the TEC correction")
    print("  corr: correlation between the day-to-day change of foF2 measured and the TEC correction")
    print("  station                  lat  month    hours    map  map+TEC  change     own  own+TEC  change   corr")
    for code in args.stations:
        for year in args.years:
            for month in args.months:
                if (year, month) not in indices:
                    continue
                r = sondes.compare(code, year, month, tec, cache, indices[(year, month)][0])
                if r is None:
                    continue
                rows.append((year, r))
                s = r["station"]
                print(f"  {code} {s['name'][:16]:16s} {s['lat']:+5.1f}  {year}-{month:02d}  {r['hours']:5d}"
                      f"  {r['map']:5.2f}  {r['map_tec']:7.2f}  {r['map_tec'] / r['map'] - 1:+6.0%}"
                      f"   {r['own']:5.2f}  {r['own_tec']:7.2f}  {r['own_tec'] / r['own'] - 1:+6.0%}  {r['corr']:5.2f}")
    print("  all the hours together, by year (errors weighted by the number of hours):")
    for year in sorted({y for y, _ in rows}):
        some = [r for y, r in rows if y == year]
        n = sum(r["hours"] for r in some)

        def together(key):
            return (sum(r[key] ** 2 * r["hours"] for r in some) / n) ** 0.5

        print(f"    {year}  {n:6,d} hours   map {together('map'):5.2f} -> {together('map_tec'):5.2f} "
              f"({together('map_tec') / together('map') - 1:+.0%})    own {together('own'):5.2f} -> {together('own_tec'):5.2f} "
              f"({together('own_tec') / together('own') - 1:+.0%})")


def main(argv=None):
    cl = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cl.add_argument("--archive", help="folder with rbn-parquet/, station-grids.csv and skimmer-grids.csv "
                                      "(or set MUFVAL_ARCHIVE)")
    sub = cl.add_subparsers(dest="command", required=True)
    sub.add_parser("places", help="where each station heard was").set_defaults(run=cmd_places)
    sp = sub.add_parser("spots", help="the base table by day, hour, band and locators")
    sp.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    sp.add_argument("--memory", default="8GB", help="memory DuckDB may take; beyond it, it uses the disk")
    sp.set_defaults(run=cmd_spots)
    tf = sub.add_parser("tec-fetch", help="download the global TEC maps (UPC-IonSAT, a map every 15 minutes)")
    tf.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    tf.add_argument("--product", choices=tuple(tec.PRODUCTS), default="uqrg", help="the product: uqrg, usrg or uadg")
    tf.add_argument("--days", nargs="+", help="the days YYYY-MM-DD to download, for the real-time products (in place of --years)")
    tf.add_argument("--workers", type=int, default=None, help="downloads at the same time (the product's own default)")
    tf.add_argument("--pause", type=float, default=None, help="seconds to wait after a download (the product's own default)")
    tf.set_defaults(run=cmd_tec_fetch)
    tt = sub.add_parser("tec-table", help="the TEC maps as one table by day, hour and cell")
    tt.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    tt.add_argument("--product", choices=tuple(tec.PRODUCTS), default="uqrg", help="the product: uqrg, usrg or uadg")
    tt.add_argument("--workers", type=int, default=4, help="files read at the same time")
    tt.set_defaults(run=cmd_tec_table)
    md = sub.add_parser("median", help="the monthly median foF2 and M(3000)F2 on the grid of the TEC maps")
    md.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    md.add_argument("--ig-floor", type=float, help="take an IG12 below this value as this value (a test)")
    md.add_argument("--out", help="write to this file and leave out/median.npz as it is")
    md.add_argument("--offset", type=float, default=0.0, help="hours after the hour at which the maps are taken; 0.5 for the middle of the hour")
    md.set_defaults(run=cmd_median)
    pl = sub.add_parser("pilot", help="what was heard on the paths of the pilot against each predictor")
    pl.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    pl.add_argument("--paths", nargs="+", default=["lu-paris", "lu-newyork", "lu-tokyo"])
    pl.add_argument("--median", default=str(paths.OUT / "median.npz"), help="the table of the monthly median to use")
    pl.set_defaults(run=cmd_pilot)
    ps = sub.add_parser("pilot-skill", help="hits and false alarms over the hours in which both ends were on the air")
    ps.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    ps.add_argument("--paths", nargs="+", default=["lu-paris", "lu-newyork", "lu-tokyo"])
    ps.add_argument("--median", default=str(paths.OUT / "median.npz"), help="the table of the monthly median to use")
    ps.set_defaults(run=cmd_pilot_skill)
    ph = sub.add_parser("pilot-history", help="the predictors of MUF against one made of what was heard in other years")
    ph.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    ph.add_argument("--paths", nargs="+", default=["lu-paris", "lu-newyork", "lu-tokyo"])
    ph.add_argument("--median", default=str(paths.OUT / "median.npz"), help="the table of the monthly median to use")
    ph.set_defaults(run=cmd_pilot_history)
    pc = sub.add_parser("pilot-ci", help="the scores of pilot-history with intervals from resampling whole days")
    pc.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    pc.add_argument("--paths", nargs="+", default=["lu-paris", "lu-newyork", "lu-tokyo"])
    pc.add_argument("--median", default=str(paths.OUT / "median.npz"), help="the table of the monthly median to use")
    pc.add_argument("--muf", nargs="+", default=["simple"],
                    help="how the MUF of the path is worked out: simple, p1240, p1240-all, or p1240@4000 for a longest hop limited to 4000 km; several can be given")
    pc.add_argument("--save", default=None, help="a folder: write the output of each --muf to pilot-ci-<muf>.txt there and print only the end")
    pc.add_argument("--resamples", type=int, default=2000)
    pc.add_argument("--seed", type=int, default=1)
    pc.set_defaults(run=cmd_pilot_ci)
    pm = sub.add_parser("pilot-misses", help="by UTC hour, the hours heard that the median MUF gave as closed")
    pm.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    pm.add_argument("--paths", nargs="+", default=["lu-paris", "lu-newyork", "lu-tokyo"])
    pm.add_argument("--median", default=str(paths.OUT / "median.npz"))
    pm.add_argument("--muf", choices=["simple", "p1240", "p1240-all"], default="p1240")
    pm.add_argument("--dmax-cap", type=float, default=None)
    pm.add_argument("--below", type=float, default=0.85, help="closed: MUF over the band below this")
    pm.set_defaults(run=cmd_pilot_misses)
    bc = sub.add_parser("beacons", help="the tables of the NCDXF beacons: hours heard, days on the air, hours of each skimmer")
    bc.add_argument("--archive")
    bc.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    bc.add_argument("--memory", default="8GB")
    bc.set_defaults(run=cmd_beacons)
    bp = sub.add_parser("beacon-pairs", help="how many pairs of beacon and skimmer have enough hours to be scored")
    bp.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    bp.add_argument("--least", type=int, default=20)
    bp.add_argument("--every", action="store_true", help="also the beacons that moved")
    bp.set_defaults(run=cmd_beacon_pairs)
    bi = sub.add_parser("beacon-ci", help="the MUF predictors against the beacons heard at skimmers, with intervals")
    bi.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    bi.add_argument("--median", default=str(paths.OUT / "median.npz"))
    bi.add_argument("--muf", nargs="+", default=["p1240@3000"], help="simple, p1240, p1240-all, p1240@3000 ...; several can be given")
    bi.add_argument("--save", default="docs/results", help="the folder for beacon-ci-<muf>.txt, with the list pair by pair")
    bi.add_argument("--every", action="store_true", help="also the beacons that moved")
    bi.add_argument("--heard", choices=["beacon", "either", "stations"], default="beacon",
                    help="what counts as heard: the beacon, some station near it, or either")
    bi.add_argument("--history", action="store_true",
                    help="also the predictor from the beacon heard in other years, and that one with TEC")
    bi.add_argument("--resamples", type=int, default=2000)
    bi.add_argument("--seed", type=int, default=1)
    bi.set_defaults(run=cmd_beacon_ci)
    br = sub.add_parser("beacon-recovered", help="the hours the median MUF gave as closed that the TEC correction opens, heard and not heard")
    br.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    br.add_argument("--median", default=str(paths.OUT / "median.npz"))
    br.add_argument("--muf", default="p1240@3000")
    br.add_argument("--below", type=float, default=0.85)
    br.set_defaults(run=cmd_beacon_recovered)
    bn = sub.add_parser("beacon-near", help="the stations near each beacon heard by each skimmer, by hour")
    bn.add_argument("--archive")
    bn.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    bn.add_argument("--memory", default="8GB")
    bn.set_defaults(run=cmd_beacon_near)
    ba = sub.add_parser("beacon-activity", help="the beacon heard against the stations near it heard, by the same skimmer")
    ba.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    ba.add_argument("--cw", action="store_true", help="count only stations heard in CW")
    ba.set_defaults(run=cmd_beacon_activity)
    from . import dataset as _dataset
    db = sub.add_parser("data-base", help="the two base tables of the data set, from the archive: stations and beacons")
    db.add_argument("--archive")
    db.add_argument("--years", type=int, nargs="+", default=list(range(2009, 2031)))
    db.add_argument("--bands", nargs="+", default=list(_dataset.BANDS), choices=list(_dataset.BANDS))
    db.add_argument("--memory", default="8GB")
    db.add_argument("--force", action="store_true", help="build again the files that are already there")
    db.set_defaults(run=cmd_data_base)
    dh = sub.add_parser("data-hours", help="the conditions of each UTC hour: Sun, solar wind, geomagnetic field, contests")
    dh.add_argument("--years", type=int, nargs="+", default=list(range(2009, 2027)))
    dh.add_argument("--no-fetch", action="store_true", help="do not download; use the files already there")
    dh.set_defaults(run=cmd_data_hours)
    dc = sub.add_parser("data-cases", help="the table of analysis, from the base tables: beacon, skimmer, band and hour")
    dc.add_argument("--years", type=int, nargs="+", default=list(range(2009, 2031)))
    dc.add_argument("--memory", default="8GB")
    dc.add_argument("--force", action="store_true")
    dc.set_defaults(run=cmd_data_cases)
    qq = sub.add_parser("q", help="put a question to the data set in SQL; the tables are cases, hours, paths, stations, beacons, crowd")
    qq.add_argument("sql", help="the query, or the name of a file .sql that holds it")
    qq.add_argument("--rows", type=int, default=60)
    qq.add_argument("--width", type=int, default=220)
    qq.add_argument("--memory", default="8GB")
    qq.set_defaults(run=cmd_q)
    dp = sub.add_parser("data-predictions", help="the TEC table of each year and the predicted MUF of every pair of beacon and locator")
    dp.add_argument("--years", type=int, nargs="+", default=list(range(2011, 2027)))
    dp.add_argument("--median", default=str(paths.OUT / "median.npz"))
    dp.add_argument("--workers", type=int, default=4)
    dp.add_argument("--memory", default="8GB")
    dp.add_argument("--product", choices=tuple(tec.PRODUCTS), default="uqrg", help="the product; for a real-time product only the TEC tables are built")
    dp.add_argument("--no-tec", action="store_true", help="do not build the TEC tables of the years")
    dp.add_argument("--force", action="store_true")
    dp.set_defaults(run=cmd_data_predictions)
    from . import giro as _giro
    for name, run, text in (("sonde-fetch", cmd_sonde_fetch, "download foF2 measured by ionosondes (GIRO)"),
                            ("sonde-check", cmd_sonde_check, "the median of the maps against the one measured"),
                            ("sonde-daily", cmd_sonde_daily, "day by day: the median and the median with TEC"),
                            ("sonde-transfer", cmd_sonde_transfer, "foF2 at one ionosonde from another, against the TEC correction")):
        sd = sub.add_parser(name, help=text)
        sd.add_argument("--stations", nargs="+", default=list(_giro.STATIONS), help="URSI codes")
        sd.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
        sd.add_argument("--months", type=int, nargs="+", default=[3, 9])
        if name == "sonde-fetch":
            sd.add_argument("--pause", type=float, default=3.0, help="seconds to wait after each request")
            sd.add_argument("--whole", action="store_true", help="one request for each station and year, kept by month")
            sd.add_argument("--char", default="foF2", help="the characteristic asked for, as GIRO names it: foF2, MUFD (the MUF for 3000 km), ...")
            sd.add_argument("--measured", action="store_true", help="only the stations and years with foF2 already kept")
            sd.add_argument("--known", action="store_true", help="add to the stations those of out/kc2g-stations.json and the candidates of the package")
        elif name != "sonde-transfer":
            sd.add_argument("--offset", type=float, default=0.0, help="hours after the hour at which the maps are taken; 0.5 for the middle of the hour")
        sd.set_defaults(run=run)
    sc = sub.add_parser("sonde-cover", help="which paths of the data set have an ionosonde near their points of reflection")
    sc.add_argument("--years", type=int, nargs="+", default=list(paths.YEARS))
    sc.add_argument("--month", type=int, default=3)
    sc.add_argument("--hop", type=float, default=3000.0)
    sc.add_argument("--radius", type=float, nargs="+", default=[500.0, 750.0, 1000.0])
    sc.add_argument("--least", type=int, default=20)
    sc.set_defaults(run=cmd_sonde_cover)
    ds = sub.add_parser("data-sondes", help="the table of foF2 by ionosonde and hour, and the MUF of the paths with an ionosonde near their points")
    ds.add_argument("--years", type=int, nargs="+", default=list(range(2011, 2027)))
    ds.add_argument("--median", default=str(paths.OUT / "median.npz"))
    ds.add_argument("--memory", default="8GB")
    ds.add_argument("--force", action="store_true")
    ds.add_argument("--product", choices=tuple(tec.PRODUCTS), default="uqrg", help="the product whose sonde_predictions are built")
    ds.add_argument("--whole", help="folder of answers of GIRO with foF2, MUF(D) and M(D), one file <code>.txt for each station")
    ds.set_defaults(run=cmd_data_sondes)
    si = sub.add_parser("sonde-ci", help="median, TEC and ionosonde against what was heard, with intervals")
    si.add_argument("--years", type=int, nargs="+", default=list(range(2011, 2027)))
    si.add_argument("--heard", choices=("beacon", "stations", "either"), default="beacon")
    si.add_argument("--near", type=int, choices=(250, 500, 1000), default=500, help="km around the beacon for the stations")
    si.add_argument("--where", default="true", help="a condition in SQL on the hours; c is cases, p sonde_predictions, h hours")
    si.add_argument("--resamples", type=int, default=2000)
    si.add_argument("--seed", type=int, default=1)
    si.add_argument("--memory", default="8GB")
    si.add_argument("--carried", action="store_true", help="add the ionosonde carried to the point by the ratio of the medians, and by that of the medians corrected by TEC")
    si.add_argument("--edge", choices=("median", "mean", "observed"), default="median",
                    help="what defines the hours on the edge: the MUF with the median, the mean of the three, or how often the pair was heard in that month at that hour")
    si.add_argument("--often", type=float, nargs=2, default=[0.1, 0.9], help="with --edge observed, the share of days heard that counts as the edge")
    si.add_argument("--own", action="store_true", help="add the ionosonde without failed scalings, and with its own M(3000)F2; only hours with all five")
    si.add_argument("--product", choices=tuple(p for p in tec.PRODUCTS if p != "uqrg"), help="add the real-time TEC of that product to the comparison")
    si.add_argument("--fallback", action="store_true", help="with --product, use the median where the real-time product is missing")
    si.add_argument("--rt-only", action="store_true", help="with --product, score the real-time TEC against the median on every hour the real-time product has a value, whether the rapid one is there or not; not with --carried, --own or --fallback")
    si.add_argument("--data", default=str(paths.OUT / "data"), help="the folder of the data set")
    si.add_argument("--save")
    si.set_defaults(run=cmd_sonde_ci)
    lc = sub.add_parser("long-ci", help="median and TEC on the long path, in the hours with the short path closed, with intervals")
    lc.add_argument("--years", type=int, nargs="+", default=list(range(2011, 2027)))
    lc.add_argument("--heard", choices=("beacon", "stations", "either"), default="beacon")
    lc.add_argument("--near", type=int, choices=(250, 500, 1000), default=500)
    lc.add_argument("--least-km", type=float, default=14000.0)
    lc.add_argument("--most-km", type=float, default=21000.0)
    lc.add_argument("--closed", type=float, default=0.7, help="the short path counts as closed with its MUF below this share of the band")
    lc.add_argument("--where", default="true")
    lc.add_argument("--resamples", type=int, default=2000)
    lc.add_argument("--seed", type=int, default=1)
    lc.add_argument("--memory", default="8GB")
    lc.add_argument("--save")
    lc.set_defaults(run=cmd_long_ci)
    ic = sub.add_parser("index-check", help="where the indices file turns into a forecast, and IG12 estimated from the sunspot numbers observed")
    ic.add_argument("--smoothed", default=str(paths.OUT / "silso-smoothed.csv"))
    ic.add_argument("--monthly", default=str(paths.OUT / "silso-monthly.csv"))
    ic.add_argument("--fit", choices=("previous", "current"), default="previous",
                    help="the months the line is fitted to: the falling part of the cycle before, or that of this cycle so far")
    ic.add_argument("--last", type=int, default=2026, help="last year to estimate")
    ic.add_argument("--write", action="store_true")
    ic.set_defaults(run=cmd_index_check)
    args = cl.parse_args(argv)
    args.run(args)


if __name__ == "__main__":
    main()
