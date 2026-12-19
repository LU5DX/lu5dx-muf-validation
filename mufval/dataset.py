"""The data set: what the archive holds, taken out once, in a form that every question can be put to.

Two base tables are made from the raw spots, a file for each year and band under out/data/:

    stations/<year>-<band>.parquet
        one row for each place of the station heard, skimmer, mode, day and UTC hour:
        dx_grid (four-character locator, NULL when the place is not known), dx_level (how the place is known),
        dx_pfx (prefix of the callsign, as the archive gives it), de (the station that runs the skimmer),
        de_grid (NULL when not known), tx_mode, day, utc_hour, spots, stations (different callsigns),
        db_med, db_max, db_min (signal-to-noise ratio reported)
        The beacons of the International Beacon Project on their own frequencies are not in it.

    beacons/<year>-<band>.parquet
        one row for each beacon, skimmer, day and UTC hour on the beacon frequency of the band:
        beacon, de, de_grid, day, utc_hour, reports, db_med, db_max, db_min, khz_med (frequency reported)

    crowd/<year>-<band>.parquet
        one row for each skimmer, day and UTC hour: de, day, utc_hour, spots, stations: what the skimmer
        reported within 2 kHz of the beacon frequency of the band, the beacons themselves left out

Nothing else reads the raw archive. The tables of analysis are made from these two (and from tables that do
not come from the archive: the ionosphere, the indices by hour, the calendar of contests).

The places of the stations are those of private/station-places.parquet at the time of the build. Better
places mean building stations/ again, which takes minutes.
"""

from pathlib import Path

import duckdb

from . import beacons, paths, places

FOLDER = paths.OUT / "data"
# band: (lowest, highest) frequency in kHz
BANDS = {"160m": (1800, 2000), "80m": (3500, 4000), "40m": (7000, 7300), "30m": (10100, 10150),
         "20m": (14000, 14350), "17m": (18068, 18168), "15m": (21000, 21450), "12m": (24890, 24990),
         "10m": (28000, 29700)}
BEACON_KHZ = {"20m": 14100, "17m": 18110, "15m": 21150, "12m": 24930, "10m": 28200}


def _connection(folder: Path, memory: str):
    folder.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.sql(f"SET memory_limit = '{memory}'")
    con.sql(f"SET temp_directory = '{folder / '_tmp'}'")
    con.sql("SET preserve_insertion_order = false")
    return con


def _years(archive: Path, years) -> list:
    return [year for year in years if any((archive / "rbn-parquet" / f"year={year}").glob("**/*.parquet"))]


def _on_beacon(band: str, column: str = "s.freq") -> str:
    f = BEACON_KHZ[band]
    return f"{column} BETWEEN {f - beacons.WINDOW} AND {f + beacons.WINDOW}"


def build_stations(archive: Path, places_file: Path, years, bands=tuple(BANDS), report=None, memory: str = "8GB",
                   force: bool = False, folder: Path = FOLDER) -> list:
    """Write stations/<year>-<band>.parquet for each year and band; one that is already there is left alone
    unless force. Returns [(year, band, rows, spots, spots with a place of the station, megabytes)]."""
    target_folder = folder / "stations"
    con = _connection(target_folder, memory)
    con.sql(f"CREATE TEMP TABLE skimmer AS {places.skimmers_sql(archive)}")
    con.sql(f"CREATE TEMP TABLE station AS SELECT dx, grid, level FROM '{places_file}'")
    names = ", ".join(f"'{name}'" for name in beacons.BEACONS)
    done = []
    for year in _years(archive, years):
        raw = f"read_parquet({paths.spot_files(archive, [year])}, hive_partitioning = true)"
        for band in bands:
            low, high = BANDS[band]
            target, part = target_folder / f"{year}-{band}.parquet", target_folder / f"{year}-{band}.part"
            if not target.is_file() or force:
                no_beacon = f"AND NOT (s.dx IN ({names}) AND {_on_beacon(band)})" if band in BEACON_KHZ else ""
                con.sql(f"""
                    COPY (
                      SELECT st.grid AS dx_grid, st.level AS dx_level, s.dx_pfx, coalesce(sk.base, s.de) AS de,
                             sk.grid AS de_grid, s.tx_mode, CAST(s.ts AS DATE) AS day,
                             CAST(hour(s.ts) AS TINYINT) AS utc_hour, count(*) AS spots,
                             count(DISTINCT s.dx) AS stations, median(s.db) AS db_med,
                             CAST(max(s.db) AS SMALLINT) AS db_max, CAST(min(s.db) AS SMALLINT) AS db_min
                      FROM {raw} s LEFT JOIN station st ON st.dx = s.dx LEFT JOIN skimmer sk ON sk.de = s.de
                      WHERE s.freq BETWEEN {low} AND {high} {no_beacon}
                      GROUP BY ALL
                    ) TO '{part}' (FORMAT parquet, COMPRESSION zstd)""")
                part.replace(target)
            rows, spots, placed = con.sql(f"""
                SELECT count(*), coalesce(sum(spots), 0), coalesce(sum(spots) FILTER (WHERE dx_grid IS NOT NULL), 0)
                FROM '{target}'""").fetchall()[0]
            row = (year, band, rows, int(spots), int(placed), target.stat().st_size / 1e6)
            done.append(row)
            if report:
                report(*row)
    return done


def build_beacons(archive: Path, years, report=None, memory: str = "8GB", force: bool = False,
                  folder: Path = FOLDER) -> list:
    """Write beacons/<year>-<band>.parquet for the five bands of the beacons. Returns [(year, band, rows,
    reports, beacons heard)]."""
    target_folder = folder / "beacons"
    con = _connection(target_folder, memory)
    con.sql(f"CREATE TEMP TABLE skimmer AS {places.skimmers_sql(archive)}")
    names = ", ".join(f"'{name}'" for name in beacons.BEACONS)
    done = []
    for year in _years(archive, years):
        raw = f"read_parquet({paths.spot_files(archive, [year])}, hive_partitioning = true)"
        for band in BEACON_KHZ:
            target, part = target_folder / f"{year}-{band}.parquet", target_folder / f"{year}-{band}.part"
            if not target.is_file() or force:
                con.sql(f"""
                    COPY (
                      SELECT s.dx AS beacon, coalesce(sk.base, s.de) AS de, sk.grid AS de_grid,
                             CAST(s.ts AS DATE) AS day, CAST(hour(s.ts) AS TINYINT) AS utc_hour,
                             count(*) AS reports, median(s.db) AS db_med, CAST(max(s.db) AS SMALLINT) AS db_max,
                             CAST(min(s.db) AS SMALLINT) AS db_min, median(s.freq) AS khz_med
                      FROM {raw} s LEFT JOIN skimmer sk ON sk.de = s.de
                      WHERE s.dx IN ({names}) AND {_on_beacon(band)}
                      GROUP BY ALL
                    ) TO '{part}' (FORMAT parquet, COMPRESSION zstd)""")
                part.replace(target)
            row = (year, band) + con.sql(f"SELECT count(*), coalesce(sum(reports), 0), count(DISTINCT beacon) FROM '{target}'").fetchall()[0]
            done.append(row)
            if report:
                report(*row)
    return done


CROWD_KHZ = 2.0


def build_crowd(archive: Path, years, report=None, memory: str = "8GB", force: bool = False, folder: Path = FOLDER) -> list:
    """Write crowd/<year>-<band>.parquet. Returns [(year, band, rows, spots)]."""
    target_folder = folder / "crowd"
    con = _connection(target_folder, memory)
    con.sql(f"CREATE TEMP TABLE skimmer AS {places.skimmers_sql(archive)}")
    names = ", ".join(f"'{name}'" for name in beacons.BEACONS)
    done = []
    for year in _years(archive, years):
        raw = f"read_parquet({paths.spot_files(archive, [year])}, hive_partitioning = true)"
        for band, khz in BEACON_KHZ.items():
            target, part = target_folder / f"{year}-{band}.parquet", target_folder / f"{year}-{band}.part"
            if not target.is_file() or force:
                con.sql(f"""
                    COPY (
                      SELECT coalesce(sk.base, s.de) AS de, CAST(s.ts AS DATE) AS day, CAST(hour(s.ts) AS TINYINT) AS utc_hour,
                             count(*) AS spots, count(DISTINCT s.dx) AS stations
                      FROM {raw} s LEFT JOIN skimmer sk ON sk.de = s.de
                      WHERE s.freq BETWEEN {khz - CROWD_KHZ} AND {khz + CROWD_KHZ} AND s.dx NOT IN ({names})
                      GROUP BY ALL
                    ) TO '{part}' (FORMAT parquet, COMPRESSION zstd)""")
                part.replace(target)
            row = (year, band) + con.sql(f"SELECT count(*), coalesce(sum(spots), 0) FROM '{target}'").fetchall()[0]
            done.append(row)
            if report:
                report(*row)
    return done


# ---------------------------------------------------------------------------------------------------------
# The table of analysis

MACROS = """
    CREATE OR REPLACE MACRO glat(g) AS (ascii(substr(g, 2, 1)) - 65) * 10 - 90 + CAST(substr(g, 4, 1) AS INT) + 0.5;
    CREATE OR REPLACE MACRO glon(g) AS (ascii(substr(g, 1, 1)) - 65) * 20 - 180 + CAST(substr(g, 3, 1) AS INT) * 2 + 1.0;
    CREATE OR REPLACE MACRO km(lat1, lon1, lat2, lon2) AS 2 * 6371 * asin(sqrt(
      pow(sin(radians(lat2 - lat1) / 2), 2) +
      cos(radians(lat1)) * cos(radians(lat2)) * pow(sin(radians(lon2 - lon1) / 2), 2)));
    -- elevation of the Sun in degrees at a place, a day and a UTC hour (taken at the middle of the hour);
    -- declination and equation of time by the usual short series, good to a fraction of a degree
    CREATE OR REPLACE MACRO sun(lat, lon, d, h) AS degrees(asin(
      sin(radians(lat)) * sin(radians(-23.44 * cos(radians(360.0 / 365.0 * (dayofyear(d) + 10))))) +
      cos(radians(lat)) * cos(radians(-23.44 * cos(radians(360.0 / 365.0 * (dayofyear(d) + 10))))) *
      cos(radians(15.0 * (h + 0.5 + lon / 15.0 - 12.0
          + (9.87 * sin(radians(2 * 360.0 / 364.0 * (dayofyear(d) - 81))) - 7.53 * cos(radians(360.0 / 364.0 * (dayofyear(d) - 81)))
             - 1.5 * sin(radians(360.0 / 364.0 * (dayofyear(d) - 81)))) / 60.0)))));
"""
NEAR_RADII = (250, 500, 1000)       # km from the beacon
POLE = (80.7, -72.7)                # north geomagnetic pole of the centred dipole, about 2020


def magnetic_latitude(lat, lon):
    """Latitude in the centred dipole, in degrees."""
    import numpy as np

    p, l, p0, l0 = np.radians(lat), np.radians(lon), np.radians(POLE[0]), np.radians(POLE[1])
    return np.degrees(np.arcsin(np.sin(p) * np.sin(p0) + np.cos(p) * np.cos(p0) * np.cos(l - l0)))


def build_paths(folder: Path = FOLDER, memory: str = "8GB") -> int:
    """paths.parquet: one row for each beacon and locator of a skimmer that ever reported a beacon.

    beacon, de_grid, km (short way), km_long, bearing (from the beacon), bearing_back (from the skimmer),
    mid_lat, mid_lon, maglat_beacon, maglat_skimmer, maglat_max (highest absolute magnetic latitude along the
    short way), maglat_max_long, crosses_magnetic_equator (short way), km_from_antipode (how far the skimmer
    is from the point opposite the beacon). Magnetic latitudes are those of the centred dipole.
    """
    import numpy as np

    from . import geo

    con = _connection(folder, memory)
    grids = [g for (g,) in con.sql(f"SELECT DISTINCT de_grid FROM '{folder / 'beacons' / '*.parquet'}' WHERE de_grid IS NOT NULL").fetchall()]
    rows = []
    for name in beacons.BEACONS:
        a = beacons.place(name)
        for grid in grids:
            b = geo.grid_centre(grid)
            short = geo.distance(*a, *b)
            lines = {}
            for way in (geo.SHORT, geo.LONG):
                length, point = geo.along(a, b, way)
                along = np.array([point(length * k / 60) for k in range(61)])
                lines[way] = magnetic_latitude(along[:, 0], along[:, 1])
            mid = geo.along(a, b, geo.SHORT)[1](short / 2)
            rows.append((name, grid, short, geo.AROUND - short, geo.bearing(*a, *b), geo.bearing(*b, *a), mid[0], mid[1],
                         float(lines[geo.SHORT][0]), float(lines[geo.SHORT][-1]), float(np.abs(lines[geo.SHORT]).max()),
                         float(np.abs(lines[geo.LONG]).max()), bool(lines[geo.SHORT].min() < 0 < lines[geo.SHORT].max()),
                         geo.AROUND / 2 - short))
    con.sql("""CREATE TABLE p (beacon VARCHAR, de_grid VARCHAR, km DOUBLE, km_long DOUBLE, bearing DOUBLE, bearing_back DOUBLE,
               mid_lat DOUBLE, mid_lon DOUBLE, maglat_beacon DOUBLE, maglat_skimmer DOUBLE, maglat_max DOUBLE,
               maglat_max_long DOUBLE, crosses_magnetic_equator BOOLEAN, km_from_antipode DOUBLE)""")
    if rows:
        con.executemany("INSERT INTO p VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
    con.sql(f"COPY p TO '{folder / 'paths.parquet'}' (FORMAT parquet, COMPRESSION zstd)")
    return len(rows)


def build_cases(years, report=None, memory: str = "8GB", force: bool = False, folder: Path = FOLDER) -> list:
    """Write cases/<year>-<band>.parquet from the base tables: one row for each beacon, skimmer and UTC hour in
    which the skimmer reported something on the band, for the skimmers that reported some beacon on that band
    in that calendar month. Nothing is decided here about which hours count: the conditions are columns.

        beacon, de, de_grid, band, day, utc_hour
        heard, reports, db_med, db_max, db_min       the beacon at this skimmer in this hour
        bcn_skimmers_day     skimmers that reported the beacon that day on any of its five frequencies
        bcn_skimmers_hour    skimmers that reported it in this hour on this band
        sk_beacons_hour      beacons this skimmer reported in this hour on this band
        sk_beacons_month     different beacons it reported on this band in the month
        sk_spots, sk_stations   what it reported on the band in the hour, beacons apart
        sk_bands             bands on which it reported something in the hour
        crowd_spots, crowd_stations   what it reported within 2 kHz of the beacon frequency
        near<R>_stations, near<R>_cw, near<R>_spots, near<R>_db_max   for R = 250, 500, 1000: stations whose
                             place is within R km of the beacon, reported by this skimmer in this hour
        sun_beacon, sun_skimmer   elevation of the Sun at each end, degrees

    Returns [(year, band, rows, megabytes)].
    """
    target_folder = folder / "cases"
    con = _connection(target_folder, memory)
    con.sql(MACROS)
    con.sql("CREATE TEMP TABLE b (beacon VARCHAR, lat DOUBLE, lon DOUBLE)")
    con.executemany("INSERT INTO b VALUES (?, ?, ?)", [(name, *beacons.place(name)) for name in beacons.BEACONS])
    done = []
    near_columns = ", ".join(
        f"sum(s.stations) FILTER (WHERE g.km <= {r}) AS near{r}_stations, "
        f"sum(s.stations) FILTER (WHERE g.km <= {r} AND s.tx_mode = 'CW') AS near{r}_cw, "
        f"sum(s.spots) FILTER (WHERE g.km <= {r}) AS near{r}_spots, "
        f"max(s.db_max) FILTER (WHERE g.km <= {r}) AS near{r}_db_max" for r in NEAR_RADII)
    near_select = ", ".join(
        f"coalesce(n.near{r}_stations, 0) AS near{r}_stations, coalesce(n.near{r}_cw, 0) AS near{r}_cw, "
        f"coalesce(n.near{r}_spots, 0) AS near{r}_spots, n.near{r}_db_max" for r in NEAR_RADII)
    for year in years:
        every_band = [f"'{p}'" for p in sorted((folder / "stations").glob(f"{year}-*.parquet"))]
        every_beacon = [f"'{p}'" for p in sorted((folder / "beacons").glob(f"{year}-*.parquet"))]
        if not every_band or not every_beacon:
            continue
        con.sql(f"""CREATE OR REPLACE TEMP TABLE bands AS
                    SELECT de, day, utc_hour, count(DISTINCT filename) AS sk_bands
                    FROM read_parquet([{", ".join(every_band)}], filename = true) GROUP BY ALL""")
        for band in BEACON_KHZ:
            stations, heard = folder / "stations" / f"{year}-{band}.parquet", folder / "beacons" / f"{year}-{band}.parquet"
            crowd = folder / "crowd" / f"{year}-{band}.parquet"
            target, part = target_folder / f"{year}-{band}.parquet", target_folder / f"{year}-{band}.part"
            if not stations.is_file() or not heard.is_file():
                continue
            if not target.is_file() or force:
                crowd_join = (f"LEFT JOIN '{crowd}' c ON c.de = a.de AND c.day = a.day AND c.utc_hour = a.utc_hour"
                              if crowd.is_file() else "LEFT JOIN (SELECT NULL AS de, NULL AS day, NULL AS utc_hour, NULL AS spots, NULL AS stations WHERE false) c ON false")
                con.sql(f"""
                    COPY (
                      WITH act AS (
                        SELECT de, any_value(de_grid) AS de_grid, day, utc_hour, sum(spots) AS sk_spots, sum(stations) AS sk_stations
                        FROM (SELECT de, de_grid, day, utc_hour, spots, stations FROM '{stations}'
                              UNION ALL SELECT de, de_grid, day, utc_hour, 0, 0 FROM '{heard}')
                        GROUP BY de, day, utc_hour),
                      sk_month AS (SELECT de, date_trunc('month', day) AS month, count(DISTINCT beacon) AS sk_beacons_month
                                   FROM '{heard}' GROUP BY ALL),
                      sk_hour AS (SELECT de, day, utc_hour, count(*) AS sk_beacons_hour FROM '{heard}' GROUP BY ALL),
                      bcn_hour AS (SELECT beacon, day, utc_hour, count(*) AS bcn_skimmers_hour FROM '{heard}' GROUP BY ALL),
                      bcn_day AS (SELECT beacon, day, count(DISTINCT de) AS bcn_skimmers_day
                                  FROM read_parquet([{", ".join(every_beacon)}]) GROUP BY ALL),
                      grids AS (SELECT DISTINCT dx_grid FROM '{stations}' WHERE dx_grid IS NOT NULL),
                      close AS (SELECT b.beacon, g.dx_grid, km(glat(g.dx_grid), glon(g.dx_grid), b.lat, b.lon) AS km
                                FROM grids g, b WHERE km(glat(g.dx_grid), glon(g.dx_grid), b.lat, b.lon) <= {max(NEAR_RADII)}),
                      near AS (SELECT g.beacon, s.de, s.day, s.utc_hour, {near_columns}
                               FROM '{stations}' s JOIN close g ON g.dx_grid = s.dx_grid GROUP BY ALL)
                      SELECT b.beacon, a.de, a.de_grid, '{band}' AS band, a.day, a.utc_hour,
                             x.beacon IS NOT NULL AS heard, coalesce(x.reports, 0) AS reports, x.db_med, x.db_max, x.db_min,
                             coalesce(d.bcn_skimmers_day, 0) AS bcn_skimmers_day, coalesce(bh.bcn_skimmers_hour, 0) AS bcn_skimmers_hour,
                             coalesce(sh.sk_beacons_hour, 0) AS sk_beacons_hour, m.sk_beacons_month,
                             a.sk_spots, a.sk_stations, coalesce(bd.sk_bands, 0) AS sk_bands,
                             coalesce(c.spots, 0) AS crowd_spots, coalesce(c.stations, 0) AS crowd_stations,
                             {near_select},
                             CAST(round(sun(b.lat, b.lon, a.day, a.utc_hour)) AS SMALLINT) AS sun_beacon,
                             CAST(round(sun(glat(a.de_grid), glon(a.de_grid), a.day, a.utc_hour)) AS SMALLINT) AS sun_skimmer
                      FROM act a
                      JOIN sk_month m ON m.de = a.de AND m.month = date_trunc('month', a.day)
                      CROSS JOIN b
                      LEFT JOIN '{heard}' x ON x.beacon = b.beacon AND x.de = a.de AND x.day = a.day AND x.utc_hour = a.utc_hour
                      LEFT JOIN bcn_day d ON d.beacon = b.beacon AND d.day = a.day
                      LEFT JOIN bcn_hour bh ON bh.beacon = b.beacon AND bh.day = a.day AND bh.utc_hour = a.utc_hour
                      LEFT JOIN sk_hour sh ON sh.de = a.de AND sh.day = a.day AND sh.utc_hour = a.utc_hour
                      LEFT JOIN bands bd ON bd.de = a.de AND bd.day = a.day AND bd.utc_hour = a.utc_hour
                      {crowd_join}
                      LEFT JOIN near n ON n.beacon = b.beacon AND n.de = a.de AND n.day = a.day AND n.utc_hour = a.utc_hour
                      WHERE a.de_grid IS NOT NULL
                    ) TO '{part}' (FORMAT parquet, COMPRESSION zstd)""")
                part.replace(target)
            row = (year, band, con.sql(f"SELECT count(*) FROM '{target}'").fetchall()[0][0], target.stat().st_size / 1e6)
            done.append(row)
            if report:
                report(*row)
    return done


PRIMARY = ("p1240", 3000.0)       # the path MUF of the columns without a suffix


def build_predictions(years, median_file: Path, report=None, memory: str = "8GB", force: bool = False,
                      folder: Path = FOLDER, chunk: int = 150) -> list:
    """Write predictions/<year>-<nnn>.parquet: the predicted MUF for each beacon and locator of a skimmer with
    the beacon heard at least once in the year, for every UTC hour of the year.

        beacon, de_grid, day, utc_hour
        muf_med, muf_tec            MHz, the better of the two ways round; path MUF by Recommendation ITU-R
                                    P.1240-2 with the longest hop limited to 3000 km; with the monthly median
                                    foF2 and with that median corrected by TEC
        muf_med_short, muf_tec_short, muf_med_long, muf_tec_long    each way apart
        muf_med_simple, muf_tec_simple   the better way with the simple path MUF (control points 2000 km from
                                    each end, 1.1 foF2 M(3000)F2)
        hops_short, hops_long       hops of each way
        fof2_near, fof2_far         median foF2 (MHz) at the control point of the short way next to the beacon,
                                    and next to the skimmer
        tec_near, tec_far           TEC over its median of the 15 days before, at the same two points

    Needs the TEC table of the year (tec-table --by-year) and the median for its months. Returns
    [(year, pairs, rows)]; a year without its TEC table is left out.
    """
    import numpy as np
    import pandas

    from . import geo, pilot, tecgrid

    target_folder = folder / "predictions"
    con = _connection(target_folder, memory)
    done = []
    for year in years:
        files = sorted((folder / "cases").glob(f"{year}-*.parquet"))
        if not files or not (tecgrid.YEARLY / f"{year}.npz").is_file():
            continue
        existing = sorted(target_folder.glob(f"{year}-*.parquet"))
        if existing and not force:
            done.append((year, None, con.sql(f"SELECT count(*) FROM read_parquet({[str(p) for p in existing]})").fetchall()[0][0]))
            if report:
                report(*done[-1])
            continue
        for path in existing:
            path.unlink()
        pairs = con.sql(f"SELECT DISTINCT beacon, de_grid FROM read_parquet({[str(p) for p in files]}) WHERE heard ORDER BY ALL").fetchall()
        try:
            sky = pilot.Ionosphere.of_year(year, median_file)
            sky.med.month(year, 1)
        except KeyError:
            raise SystemExit(f"the table of the median has no {year}: python -m mufval.cli median --years ...")
        days = np.array(sky.days, dtype="datetime64[D]")
        day_column, hour_column = np.repeat(days, 24), np.tile(np.arange(24, dtype=np.int8), days.size)
        rows, block, part = 0, [], 0

        def flush():
            nonlocal block, part
            if block:
                frame = pandas.concat(block, ignore_index=True)
                con.register("frame", frame)
                con.sql(f"COPY (SELECT * REPLACE (CAST(day AS DATE) AS day) FROM frame) TO '{target_folder / f'{year}-{part:03d}.parquet'}' (FORMAT parquet, COMPRESSION zstd)")
                con.unregister("frame")
                block, part = [], part + 1

        for n, (beacon, grid) in enumerate(pairs, 1):
            a, b = beacons.place(beacon), geo.grid_centre(grid)
            main, simple = sky.path(a, b, *PRIMARY), sky.path(a, b, "simple")
            with np.errstate(all="ignore"), __import__("warnings").catch_warnings():
                __import__("warnings").simplefilter("ignore", RuntimeWarning)
                best = {kind: np.nanmax(np.stack([main[geo.SHORT][kind], main[geo.LONG][kind]]), axis=0) for kind in ("med", "tec")}
                plain = {kind: np.nanmax(np.stack([simple[geo.SHORT][kind], simple[geo.LONG][kind]]), axis=0) for kind in ("med", "tec")}
            points = main[geo.SHORT]["points"]
            near, far = sky.at(*points[0], True), sky.at(*points[-1], True)
            flat = lambda x: np.asarray(x, dtype=np.float32).ravel()                              # noqa: E731
            block.append(pandas.DataFrame({
                "beacon": beacon, "de_grid": grid, "day": day_column, "utc_hour": hour_column,
                "muf_med": flat(best["med"]), "muf_tec": flat(best["tec"]),
                "muf_med_short": flat(main[geo.SHORT]["med"]), "muf_tec_short": flat(main[geo.SHORT]["tec"]),
                "muf_med_long": flat(main[geo.LONG]["med"]), "muf_tec_long": flat(main[geo.LONG]["tec"]),
                "muf_med_simple": flat(plain["med"]), "muf_tec_simple": flat(plain["tec"]),
                "hops_short": np.int8(max(main[geo.SHORT]["hops"], key=main[geo.SHORT]["hops"].get)),
                "hops_long": np.int8(max(main[geo.LONG]["hops"], key=main[geo.LONG]["hops"].get)),
                "fof2_near": flat(near[0]), "fof2_far": flat(far[0]),
                "tec_near": flat(near[3] ** 2), "tec_far": flat(far[3] ** 2)}))
            rows += day_column.size
            if n % chunk == 0:
                flush()
                sky.cache.clear()
                if report:
                    report(year, n, rows, len(pairs))
        flush()
        done.append((year, len(pairs), rows))
        if report:
            report(year, len(pairs), rows, len(pairs))
    return done


def connect(folder: Path = FOLDER, memory: str = "8GB"):
    """A connection with every table of the data set as a view, and the macros: cases, hours, paths, stations,
    beacons, crowd (and predictions, history when they are there). stations, beacons and crowd carry the year
    and the band of the file they come from."""
    con = _connection(folder, memory)
    con.sql(MACROS)
    for name in ("cases", "predictions", "history"):
        if any((folder / name).glob("*.parquet")):
            con.sql(f"CREATE VIEW {name} AS SELECT * FROM read_parquet('{folder / name / '*.parquet'}', union_by_name = true)")
    for name in ("stations", "beacons", "crowd"):
        if any((folder / name).glob("*.parquet")):
            con.sql(f"""CREATE VIEW {name} AS SELECT * EXCLUDE (filename),
                        CAST(regexp_extract(filename, '(\\d{{4}})-(\\d+m)\\.parquet$', 1) AS INT) AS year,
                        regexp_extract(filename, '(\\d{{4}})-(\\d+m)\\.parquet$', 2) AS band
                        FROM read_parquet('{folder / name / '*.parquet'}', filename = true)""")
    for name in ("hours", "paths"):
        if (folder / f"{name}.parquet").is_file():
            con.sql(f"CREATE VIEW {name} AS SELECT * FROM '{folder / f'{name}.parquet'}'")
    return con
