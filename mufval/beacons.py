"""The beacons of the NCDXF/IARU International Beacon Project as transmitters of known place and schedule.

Eighteen beacons transmit in turn on 14100, 18110, 21150, 24930 and 28200 kHz, each for ten seconds every
three minutes on each frequency, day and night, with 100 W to a vertical antenna (then three steps of lower
power, which the skimmers do not need). A beacon is on the air whether anybody is on the band or not, which
is what the spots of ordinary stations cannot tell.

Three tables are made from the archive, one file a year each, under out/beacons/:

    heard-<year>          beacon, de, de_grid, band, day, utc_hour, spots, db (the median of the hour)
    onair-<year>          beacon, day: the days in which somebody reported the beacon on any of the five
                          frequencies
    skimmer-hours-<year>  de, de_grid, band, day, utc_hour, spots, stations: the hours in which each skimmer
                          reported anything on the band

de is the callsign of the station that runs the skimmer (several receivers of one station count as one).

An hour is testable for a beacon, a skimmer and a band when the beacon was on the air that day, the skimmer
reported something on the band in that hour, and the skimmer reported some beacon on that band in that month
(many skimmers do not cover the frequency of the beacons, above all on 10 m). It is heard when the skimmer
reported the beacon in that hour.

Places: the grid squares of the list of the project (ncdxf.org/beacon/beaconlocations.html, read in December
2026). Beacons that moved by more than the size of a cell of the maps during the period are marked and left
out by default.
"""

from pathlib import Path

import duckdb

from . import paths, places

FREQUENCIES = (14100, 18110, 21150, 24930, 28200)     # kHz
BAND_OF = {21150: "15m", 28200: "10m"}
WINDOW = 0.5                                          # kHz either side

# callsign: (place, grid square or (lat, lon), None or why it is left out by default)
BEACONS = {
    "4U1UN":  ("New York", "FN30as", None),
    "VE8AT":  ("Inuvik, earlier Eureka", "CP38gh", "moved from Eureka (80 N) to Inuvik (68 N) at a date not established here"),
    "W6WX":   ("Mt. Umunhum, California", "CM97bd", None),
    "KH6RS":  ("Maui", "BL10ts", None),
    "KH6WO":  ("Laie, Oahu", (21.63, -157.92), None),             # the beacon of Hawaii until 2015
    "ZL6B":   ("Masterton", "RE78tw", None),
    "VK6RBP": ("Roleystone", "OF87av", None),
    "JA2IGY": ("Mt. Asama", "PM84jk", None),
    "RR9O":   ("Novosibirsk", "NO14kx", None),
    "VR2B":   ("Hong Kong", "OL72bg", None),
    "4S7B":   ("Colombo", "MJ96wv", None),
    "ZS6DN":  ("Pretoria", "KG33xi", None),
    "5Z4B":   ("Kikuyu, earlier Kilifi", "KI88hr", "moved some 450 km within Kenya at a date not established here"),
    "4X6TU":  ("Tel Aviv", "KM72jb", None),
    "OH2B":   ("Lohja", "KP20eh", None),
    "CS3B":   ("Madeira", "IM12jt", None),
    "LU4AA":  ("Buenos Aires", "GF05tj", None),
    "OA4B":   ("Lima", "FH17mw", None),
    "YV5B":   ("Caracas", (10.42, -66.85), None),                 # place from a copy of an older list of the project
}


def square_centre(grid: str):
    """(lat, lon) of the centre of a six-character grid square."""
    g = grid.upper()
    lon = (ord(g[0]) - 65) * 20 - 180 + int(g[2]) * 2 + (ord(g[4]) - 65) * (5 / 60) + 2.5 / 60
    lat = (ord(g[1]) - 65) * 10 - 90 + int(g[3]) + (ord(g[5]) - 65) * (2.5 / 60) + 1.25 / 60
    return lat, lon


def place(beacon: str):
    """(lat, lon) of a beacon."""
    where = BEACONS[beacon][1]
    return where if isinstance(where, tuple) else square_centre(where)


def used(every: bool = False) -> list:
    return [beacon for beacon, (_, _, out) in BEACONS.items() if every or out is None]


def _near(column: str, frequencies) -> str:
    return "(" + " OR ".join(f"{column} BETWEEN {f - WINDOW} AND {f + WINDOW}" for f in frequencies) + ")"


def build(archive: Path, folder: Path, years, report=None, memory: str = "8GB") -> list:
    """Write the three tables for each year that the archive has; returns [(year, heard rows, beacon spots,
    days on the air summed over beacons, skimmer hours)]."""
    folder.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.sql(f"SET memory_limit = '{memory}'")
    con.sql(f"SET temp_directory = '{folder / '_tmp'}'")
    con.sql("SET preserve_insertion_order = false")
    con.sql(f"CREATE TEMP TABLE skimmer AS {places.skimmers_sql(archive)}")
    names = ", ".join(f"'{beacon}'" for beacon in BEACONS)
    band = "CASE " + " ".join(f"WHEN s.freq BETWEEN {f - WINDOW} AND {f + WINDOW} THEN '{b}'" for f, b in BAND_OF.items()) + " END"
    done = []
    for year in years:
        if not any((archive / "rbn-parquet" / f"year={year}").glob("**/*.parquet")):
            continue
        raw = f"read_parquet({paths.spot_files(archive, [year])}, hive_partitioning = true)"

        def write(name, query):
            part, target = folder / f"{name}-{year}.part", folder / f"{name}-{year}.parquet"
            con.sql(f"COPY ({query}) TO '{part}' (FORMAT parquet, COMPRESSION zstd)")
            part.replace(target)
            return target

        heard = write("heard", f"""
            SELECT s.dx AS beacon, sk.base AS de, sk.grid AS de_grid, {band} AS band, CAST(s.ts AS DATE) AS day,
                   CAST(hour(s.ts) AS TINYINT) AS utc_hour, count(*) AS spots, median(s.db) AS db
            FROM {raw} s JOIN skimmer sk ON sk.de = s.de
            WHERE s.dx IN ({names}) AND {_near('s.freq', BAND_OF)}
            GROUP BY ALL""")
        onair = write("onair", f"""
            SELECT s.dx AS beacon, CAST(s.ts AS DATE) AS day, count(*) AS spots
            FROM {raw} s WHERE s.dx IN ({names}) AND {_near('s.freq', FREQUENCIES)}
            GROUP BY ALL""")
        hours = write("skimmer-hours", f"""
            SELECT sk.base AS de, sk.grid AS de_grid, {paths.band_case('s.freq')} AS band, CAST(s.ts AS DATE) AS day,
                   CAST(hour(s.ts) AS TINYINT) AS utc_hour, count(*) AS spots, count(DISTINCT s.dx) AS stations
            FROM {raw} s JOIN skimmer sk ON sk.de = s.de
            WHERE {paths.band_filter('s.freq')}
            GROUP BY ALL""")
        row = (year,) + con.sql(f"""
            SELECT (SELECT count(*) FROM '{heard}'), (SELECT coalesce(sum(spots), 0) FROM '{heard}'),
                   (SELECT count(*) FROM '{onair}'), (SELECT count(*) FROM '{hours}')""").fetchall()[0]
        done.append(row)
        if report:
            report(*row)
    return done


def cases_sql(folder: Path, years, beacons=None) -> str:
    """SQL: one row for each testable hour of a beacon, a skimmer and a band in `years`:
    beacon, de, de_grid, band, day, utc_hour, heard (true or false), db (of the hour, when heard), stations
    (how many different stations the skimmer reported on the band in that hour), reports (how many times the
    skimmer reported the beacon in that hour)."""
    years = list(years)
    names = ", ".join(f"'{beacon}'" for beacon in (beacons or used()))

    def table(name):
        return "read_parquet([" + ", ".join(f"'{folder / f'{name}-{year}.parquet'}'" for year in years) + "])"

    return f"""
        WITH heard AS (SELECT * FROM {table('heard')} WHERE beacon IN ({names})),
        capable AS (SELECT DISTINCT de, band, date_trunc('month', day) AS month FROM {table('heard')}),
        onair AS (SELECT beacon, day FROM {table('onair')} WHERE beacon IN ({names}))
        SELECT o.beacon, h.de, h.de_grid, h.band, h.day, h.utc_hour, x.beacon IS NOT NULL AS heard, x.db,
               h.stations, coalesce(x.spots, 0) AS reports
        FROM {table('skimmer-hours')} h
        JOIN capable c ON c.de = h.de AND c.band = h.band AND c.month = date_trunc('month', h.day)
        JOIN onair o ON o.day = h.day
        LEFT JOIN heard x ON x.beacon = o.beacon AND x.de = h.de AND x.band = h.band AND x.day = h.day
                         AND x.utc_hour = h.utc_hour"""


def pairs(folder: Path, years, least: int = 20, every: bool = False) -> list:
    """One row for each beacon, skimmer, band and year: (beacon, de, de_grid, band, year, km, testable, heard).
    km is the distance by the short path from the beacon to the centre of the locator of the skimmer."""
    con = duckdb.connect()
    con.sql("SET memory_limit = '8GB'")
    con.sql(f"SET temp_directory = '{folder / '_tmp'}'")
    con.sql("SET preserve_insertion_order = false")
    con.sql("CREATE TEMP TABLE b (beacon VARCHAR, lat DOUBLE, lon DOUBLE)")
    con.executemany("INSERT INTO b VALUES (?, ?, ?)", [(beacon, *place(beacon)) for beacon in used(every)])
    con.sql("""
        CREATE MACRO glat(g) AS (ascii(substr(g, 2, 1)) - 65) * 10 - 90 + CAST(substr(g, 4, 1) AS INT) + 0.5;
        CREATE MACRO glon(g) AS (ascii(substr(g, 1, 1)) - 65) * 20 - 180 + CAST(substr(g, 3, 1) AS INT) * 2 + 1.0;
        CREATE MACRO km(lat1, lon1, lat2, lon2) AS 2 * 6371 * asin(sqrt(
          pow(sin(radians(lat2 - lat1) / 2), 2) +
          cos(radians(lat1)) * cos(radians(lat2)) * pow(sin(radians(lon2 - lon1) / 2), 2)));
    """)
    return con.sql(f"""
        SELECT c.beacon, c.de, c.de_grid, c.band, year(c.day) AS year,
               round(km(b.lat, b.lon, glat(c.de_grid), glon(c.de_grid))) AS km,
               count(*) AS testable, count(*) FILTER (WHERE c.heard) AS heard
        FROM ({cases_sql(folder, years, used(every))}) c JOIN b ON b.beacon = c.beacon
        GROUP BY ALL ORDER BY ALL
    """).fetchall()


def _connection(folder: Path):
    con = duckdb.connect()
    con.sql("SET memory_limit = '8GB'")
    con.sql(f"SET temp_directory = '{folder / '_tmp'}'")
    con.sql("SET preserve_insertion_order = false")
    return con


HEARD = ("beacon", "either", "stations")


def groups(folder: Path, years, sky, muf: str = "simple", cap=None, least: int = 20, beyond: float = 4000.0,
           every: bool = False, report=None, heard_by: str = "beacon", past: dict = None) -> list:
    """[(label, year, band, cases, tags, extra)] for every beacon, skimmer, band and year with at least
    `least` testable hours heard and as many not heard, and more than `beyond` km apart.

    cases: {"day", "heard", "scores": [median MUF over the band, the same with TEC]}; extra: {"hour", "db",
    "stations", "reports"}, in the same order. The hours in which a predictor has no value are left out.
    sky: a pilot.Ionosphere for those years. tags: the classes of the pair, for the pooled figures.

    heard_by: what counts as heard in an hour. "beacon": the skimmer reported the beacon. "stations": it
    reported some station within NEAR_KM of the beacon (build_near). "either": one or the other. The pairs
    and their testable hours are the same in the three cases, chosen by the beacon alone.
    """
    if heard_by not in HEARD:
        raise SystemExit(f"heard by {', '.join(HEARD)}")
    # past: what history_scores() gives. With it the scores are four: the two of the MUF, the share heard in
    # other years, and that share moved by what TEC says of the day, as in pilot.scored_cases.
    import numpy as np

    from . import geo, pilot

    table = pairs(folder, years, every=every)
    keep = [r for r in table if r[7] >= least and r[6] - r[7] >= least and r[5] > beyond]
    con = _connection(folder)
    con.sql("CREATE TEMP TABLE keep (beacon VARCHAR, de VARCHAR, band VARCHAR, year INT, gid INT)")
    con.executemany("INSERT INTO keep VALUES (?, ?, ?, ?, ?)", [(r[0], r[1], r[3], r[4], i) for i, r in enumerate(keep)])
    near_column = near_join = ""
    if heard_by != "beacon":
        near = "read_parquet([" + ", ".join(f"'{folder / f'near-{year}.parquet'}'" for year in years) + "])"
        near_column = ", coalesce(n.stations, 0) AS near"
        near_join = (f"LEFT JOIN {near} n ON n.beacon = c.beacon AND n.de = c.de AND n.band = c.band "
                     "AND n.day = c.day AND n.utc_hour = c.utc_hour")
    got = con.sql(f"""
        SELECT k.gid, c.day, c.utc_hour, c.heard, c.db, c.stations, c.reports{near_column}
        FROM ({cases_sql(folder, years, used(every))}) c
        JOIN keep k ON k.beacon = c.beacon AND k.de = c.de AND k.band = c.band AND k.year = year(c.day)
        {near_join}
        ORDER BY k.gid, c.day, c.utc_hour
    """).fetchnumpy()
    gid = np.asarray(got["gid"])
    day = np.asarray(got["day"]).astype("datetime64[D]")
    hour = np.asarray(got["utc_hour"]).astype(int)
    heard = np.asarray(got["heard"]).astype(bool)
    if heard_by != "beacon":
        others = np.asarray(got["near"]).astype(int) > 0
        heard = others if heard_by == "stations" else heard | others
    db = np.ma.filled(np.ma.masked_invalid(np.ma.asarray(got["db"], dtype=float)), np.nan)
    stations = np.asarray(got["stations"]).astype(int)
    reports = np.asarray(got["reports"]).astype(int)
    starts = np.flatnonzero(np.r_[True, gid[1:] != gid[:-1]])
    ends = np.r_[starts[1:], gid.size]
    first = np.datetime64(sky.days[0])
    row_of_day = {np.datetime64(d): i for i, d in enumerate(sky.days)}
    buenos_aires = (-34.6, -58.4)
    result, mufs = [], {}
    for n, (start, end) in enumerate(zip(starts, ends)):
        beacon, de, grid, band, year, km = keep[int(gid[start])][:6]
        a, b = place(beacon), geo.grid_centre(grid)
        if (beacon, grid) not in mufs:
            mufs[(beacon, grid)] = sky.best(a, b, muf, cap)
        med, tec = mufs[(beacon, grid)]
        rows = np.array([row_of_day.get(d, -1) for d in day[start:end]])
        ok = rows >= 0
        m = np.full(rows.size, np.nan)
        t = np.full(rows.size, np.nan)
        m[ok] = med[rows[ok], hour[start:end][ok]] / pilot.BAND_MHZ[band]
        t[ok] = tec[rows[ok], hour[start:end][ok]] / pilot.BAND_MHZ[band]
        ok = ~np.isnan(m) & ~np.isnan(t)
        scores = [m, t]
        if past is not None:
            share = np.full(rows.size, np.nan)
            table = past["scores"].get((beacon, de, band))
            if table is not None:
                at = np.array([past["row"].get(d, -1) for d in day[start:end]])
                good = at >= 0
                share[good] = table[at[good], hour[start:end][good]]
            ok &= ~np.isnan(share)
            with np.errstate(invalid="ignore", divide="ignore"):
                scores += [share, share * np.clip(t / m, 0.5, 2.0)]
        pick = np.arange(start, end)[ok]
        tags = {f"{band} {year}", f"{band}", "%s km" % ("4,000-7,000" if km <= 7000 else "7,000-10,000" if km <= 10000
                                                         else "10,000-13,000" if km <= 13000 else "over 13,000")}
        if beacon == "LU4AA" or geo.distance(*b, *buenos_aires) <= 1000:
            tags.add("an end within 1,000 km of Buenos Aires")
        result.append((f"{beacon} heard at {de} ({grid}), {km:,.0f} km", year, band,
                       {"day": day[pick], "heard": heard[pick], "scores": [x[ok] for x in scores]}, tags,
                       {"hour": hour[pick], "db": db[pick], "stations": stations[pick], "reports": reports[pick]}))
        if report:
            report(n + 1, starts.size)
    return result


def flanks(scored: list, below: float = 0.85, open_from: float = 1.0, least: int = 10) -> list:
    """For each group of groups(): among the hours heard, the signal in those the median MUF gave as closed
    (below `below` of the band) against those it gave as open (at least `open_from`).

    Rows (label, year, band, hours closed, hours open, difference of the medians of db (closed minus open),
    the same within thirds of the occupation of the band at the skimmer, median of stations reported in the
    closed hours, the same in the open ones, mean number of reports of the beacon in a closed hour, the same
    in an open one, median db of the closed hours, of the open ones); only groups with at least `least`
    hours heard of each kind.

    A skimmer reports only what it decodes, so the db of the hours heard is cut off from below and says
    little about signals near the threshold. The number of reports in the hour is not cut off in that way:
    the beacon transmits twenty times an hour, and a signal near the threshold is decoded fewer times.
    """
    import numpy as np

    rows = []
    for label, year, band, cases, _, extra in scored:
        heard = cases["heard"] & ~np.isnan(extra["db"])
        margin = cases["scores"][0]
        closed, opened = heard & (margin < below), heard & (margin >= open_from)
        if closed.sum() < least or opened.sum() < least:
            continue
        db, busy = extra["db"], extra["stations"]
        plain = float(np.median(db[closed]) - np.median(db[opened]))
        cuts = np.quantile(busy[closed | opened], [1 / 3, 2 / 3])
        third = np.digitize(busy, cuts, right=True)
        within = [float(np.median(db[closed & (third == k)]) - np.median(db[opened & (third == k)]))
                  for k in range(3) if (closed & (third == k)).sum() >= 5 and (opened & (third == k)).sum() >= 5]
        rows.append((label, year, band, int(closed.sum()), int(opened.sum()), plain,
                     float(np.mean(within)) if within else float("nan"),
                     float(np.median(busy[closed])), float(np.median(busy[opened])),
                     float(extra["reports"][closed].mean()), float(extra["reports"][opened].mean()),
                     float(np.median(db[closed])), float(np.median(db[opened]))))
    return rows


def recovered(scored: list, below: float = 0.85) -> list:
    """For each group of groups(): among the testable hours that the median MUF gave as closed (below `below`
    of the band), how many the TEC-corrected MUF no longer gives as closed, apart for the hours heard and for
    those not heard; and the reverse among the hours the median did not give as closed.

    Rows (label, year, band, closed and heard, of them moved to not closed, closed and not heard, of them
    moved, not closed and heard, of them moved to closed, not closed and not heard, of them moved).
    A correction that only raised or lowered the MUF at random would move the same share of hours heard and
    not heard.
    """
    rows = []
    for label, year, band, cases, _, _ in scored:
        heard = cases["heard"]
        med, tec = cases["scores"]
        shut, shut_tec = med < below, tec < below
        rows.append((label, year, band,
                     int((shut & heard).sum()), int((shut & heard & ~shut_tec).sum()),
                     int((shut & ~heard).sum()), int((shut & ~heard & ~shut_tec).sum()),
                     int((~shut & heard).sum()), int((~shut & heard & shut_tec).sum()),
                     int((~shut & ~heard).sum()), int((~shut & ~heard & shut_tec).sum())))
    return rows


NEAR_KM = 500.0     # a station is near a beacon when the centre of its locator is within this distance


def build_near(archive: Path, places_file: Path, folder: Path, years, radius: float = NEAR_KM, report=None,
               memory: str = "8GB") -> list:
    """near-<year>.parquet under folder: beacon, de, band, day, utc_hour, stations, cw_stations, spots.

    One row for each hour in which a skimmer reported, on 15 or 10 m, some station whose place is within
    `radius` km of a beacon: how many different stations, how many of them in CW, and how many spots. The
    beacons themselves are not counted, nor anything within 0.5 kHz of their frequencies. de is the station
    that runs the skimmer, as in the other tables. Returns [(year, rows, spots)].
    """
    con = _connection(folder)
    con.sql(f"SET memory_limit = '{memory}'")
    con.sql(f"CREATE TEMP TABLE skimmer AS {places.skimmers_sql(archive)}")
    con.sql("CREATE TEMP TABLE b (beacon VARCHAR, lat DOUBLE, lon DOUBLE)")
    con.executemany("INSERT INTO b VALUES (?, ?, ?)", [(beacon, *place(beacon)) for beacon in BEACONS])
    con.sql("""
        CREATE MACRO glat(g) AS (ascii(substr(g, 2, 1)) - 65) * 10 - 90 + CAST(substr(g, 4, 1) AS INT) + 0.5;
        CREATE MACRO glon(g) AS (ascii(substr(g, 1, 1)) - 65) * 20 - 180 + CAST(substr(g, 3, 1) AS INT) * 2 + 1.0;
        CREATE MACRO km(lat1, lon1, lat2, lon2) AS 2 * 6371 * asin(sqrt(
          pow(sin(radians(lat2 - lat1) / 2), 2) +
          cos(radians(lat1)) * cos(radians(lat2)) * pow(sin(radians(lon2 - lon1) / 2), 2)));
    """)
    names = ", ".join(f"'{beacon}'" for beacon in BEACONS)
    con.sql(f"""
        CREATE TEMP TABLE close AS
        SELECT st.dx, b.beacon FROM '{places_file}' st, b
        WHERE st.dx NOT IN ({names}) AND km(glat(st.grid), glon(st.grid), b.lat, b.lon) <= {radius}""")
    done = []
    for year in years:
        if not any((archive / "rbn-parquet" / f"year={year}").glob("**/*.parquet")):
            continue
        raw = f"read_parquet({paths.spot_files(archive, [year])}, hive_partitioning = true)"
        part, target = folder / f"near-{year}.part", folder / f"near-{year}.parquet"
        con.sql(f"""
            COPY (
              SELECT c.beacon, sk.base AS de, {paths.band_case('s.freq')} AS band, CAST(s.ts AS DATE) AS day,
                     CAST(hour(s.ts) AS TINYINT) AS utc_hour, count(DISTINCT s.dx) AS stations,
                     count(DISTINCT s.dx) FILTER (WHERE s.tx_mode = 'CW') AS cw_stations, count(*) AS spots
              FROM {raw} s JOIN skimmer sk ON sk.de = s.de JOIN close c ON c.dx = s.dx
              WHERE {paths.band_filter('s.freq')} AND NOT {_near('s.freq', BAND_OF)}
              GROUP BY ALL
            ) TO '{part}' (FORMAT parquet, COMPRESSION zstd)""")
        part.replace(target)
        row = (year,) + con.sql(f"SELECT count(*), coalesce(sum(spots), 0) FROM '{target}'").fetchall()[0]
        done.append(row)
        if report:
            report(*row)
    return done


def activity(folder: Path, years, least: int = 20, beyond: float = 4000.0, cw_only: bool = False) -> list:
    """Over the testable hours of the pairs that groups() uses: the beacon heard or not, against stations near
    the beacon heard or not by the same skimmer in the same hour.

    Rows (beacon, band, year, weekend (true for Saturday and Sunday, UTC), block of local solar time at the
    beacon (0 to 3, six hours each from midnight), testable hours, beacon heard, stations heard, both).
    """
    table = pairs(folder, years)
    keep = [r for r in table if r[7] >= least and r[6] - r[7] >= least and r[5] > beyond]
    con = _connection(folder)
    con.sql("CREATE TEMP TABLE keep (beacon VARCHAR, de VARCHAR, band VARCHAR, year INT)")
    con.executemany("INSERT INTO keep VALUES (?, ?, ?, ?)", [(r[0], r[1], r[3], r[4]) for r in keep])
    con.sql("CREATE TEMP TABLE b (beacon VARCHAR, lon DOUBLE)")
    con.executemany("INSERT INTO b VALUES (?, ?)", [(beacon, place(beacon)[1]) for beacon in used()])
    near = "read_parquet([" + ", ".join(f"'{folder / f'near-{year}.parquet'}'" for year in years) + "])"
    column = "cw_stations" if cw_only else "stations"
    return con.sql(f"""
        SELECT c.beacon, c.band, year(c.day) AS year, dayofweek(c.day) IN (0, 6) AS weekend,
               CAST(floor((((c.utc_hour + b.lon / 15.0) % 24 + 24) % 24) / 6) AS INT) AS block,
               count(*) AS testable, count(*) FILTER (WHERE c.heard) AS beacon_heard,
               count(*) FILTER (WHERE coalesce(n.{column}, 0) > 0) AS stations_heard,
               count(*) FILTER (WHERE c.heard AND coalesce(n.{column}, 0) > 0) AS both_heard
        FROM ({cases_sql(folder, years, used())}) c
        JOIN keep k ON k.beacon = c.beacon AND k.de = c.de AND k.band = c.band AND k.year = year(c.day)
        JOIN b ON b.beacon = c.beacon
        LEFT JOIN {near} n ON n.beacon = c.beacon AND n.de = c.de AND n.band = c.band AND n.day = c.day
                           AND n.utc_hour = c.utc_hour
        GROUP BY ALL ORDER BY ALL
    """).fetchall()


def history_scores(folder: Path, every_year, target_years, ig12: dict, least: int = 20, beyond: float = 4000.0,
                   report=None) -> dict:
    """The predictor from history for the pairs that groups() uses, from the beacon heard in other years.

    For each beacon, skimmer and band, the share heard among the testable hours of the other years that are
    near in time of the year, IG12 and UTC hour (mufval.history; the windows of pilot.HIST_STAGES). Returns
    {"scores": {(beacon, de, band): [target day, 24]}, "row": {date as datetime64[D]: row of a target day}}.
    every_year: the years to draw on, those of the tables under folder; target_years: the years scored.
    """
    import numpy as np

    from . import history

    every_year = [year for year in every_year if (folder / f"heard-{year}.parquet").is_file()]
    table = pairs(folder, target_years)
    wanted = sorted({(r[0], r[1], r[3]) for r in table if r[7] >= least and r[6] - r[7] >= least and r[5] > beyond})
    con = _connection(folder)
    con.sql("CREATE TEMP TABLE wanted (beacon VARCHAR, de VARCHAR, band VARCHAR, tid INT)")
    con.executemany("INSERT INTO wanted VALUES (?, ?, ?, ?)", [(*key, i) for i, key in enumerate(wanted)])
    got = con.sql(f"""
        SELECT w.tid, c.day, sum(CAST(1 AS BIGINT) << CAST(c.utc_hour AS BIGINT)) AS testable,
               sum(CASE WHEN c.heard THEN CAST(1 AS BIGINT) << CAST(c.utc_hour AS BIGINT) ELSE 0 END) AS heard
        FROM ({cases_sql(folder, every_year, used())}) c
        JOIN wanted w ON w.beacon = c.beacon AND w.de = c.de AND w.band = c.band
        GROUP BY ALL ORDER BY w.tid, c.day
    """).fetchnumpy()
    calendar = history.Calendar(every_year, ig12)
    targets = np.array([i for i, d in enumerate(calendar.days) if d.year in set(target_years)])
    near = history.nearness(calendar, targets)
    first = np.datetime64(calendar.days[0])
    tid = np.asarray(got["tid"])
    row = (np.asarray(got["day"]).astype("datetime64[D]") - first).astype(int)
    bits = np.arange(24)
    t_mask, h_mask = np.asarray(got["testable"]).astype(np.int64), np.asarray(got["heard"]).astype(np.int64)
    starts = np.flatnonzero(np.r_[True, tid[1:] != tid[:-1]]) if tid.size else np.array([], dtype=int)
    ends = np.r_[starts[1:], tid.size]
    scores = {}
    for n, (start, end) in enumerate(zip(starts, ends)):
        testable = np.zeros((len(calendar.days), 24), dtype=np.float32)
        heard = np.zeros_like(testable)
        testable[row[start:end]] = (t_mask[start:end, None] >> bits) & 1
        heard[row[start:end]] = (h_mask[start:end, None] >> bits) & 1
        scores[wanted[int(tid[start])]] = history.score(testable, heard, calendar, targets, near).astype(np.float32)
        if report:
            report(n + 1, starts.size)
    return {"scores": scores, "row": {np.datetime64(calendar.days[i]): k for k, i in enumerate(targets)}}
