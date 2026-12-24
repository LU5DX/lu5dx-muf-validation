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
import numpy as np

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

    beacon, de_grid, km (short path), km_long, bearing (from the beacon), bearing_back (from the skimmer),
    mid_lat, mid_lon, maglat_beacon, maglat_skimmer, maglat_max (highest absolute magnetic latitude along the
    short path), maglat_max_long, crosses_magnetic_equator (short path), km_from_antipode (how far the skimmer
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
        muf_med, muf_tec            MHz, the better of the two paths; path MUF by Recommendation ITU-R
                                    P.1240-2 with the longest hop limited to 3000 km; with the monthly median
                                    foF2 and with that median corrected by TEC
        muf_med_short, muf_tec_short, muf_med_long, muf_tec_long    each path apart
        muf_med_simple, muf_tec_simple   the better path with the simple path MUF (control points 2000 km from
                                    each end, 1.1 foF2 M(3000)F2)
        hops_short, hops_long       hops of each path
        fof2_near, fof2_far         median foF2 (MHz) at the control point of the short path next to the beacon,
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


def build_sondes(source: Path = None, report=None, memory: str = "8GB", folder: Path = FOLDER) -> tuple:
    """sondes.parquet: foF2 measured by the ionosondes, one row for each station and UTC hour with a sounding.

        station (URSI code), name, lat, lon      as the database gives them
        day, utc_hour
        fof2         MHz, the median of the soundings from hh:00 to hh:59 that pass the filter of giro.read
        soundings    how many

    From the answers kept under out/giro/. Returns (stations, rows).
    """
    import pandas

    from . import giro

    source = source or giro.FOLDER
    con = _connection(folder, memory)
    frames, stations = [], 0
    codes = sorted(p for p in source.glob("*") if p.is_dir())
    for n, path in enumerate(codes, 1):
        days, hours, values, station = [], [], [], None
        for file in sorted(path.glob("????-??.txt")):
            got, times, fof2 = giro.read(file)
            if got is None or not fof2.size:
                continue
            station = got
            day = times.astype("datetime64[D]")
            days.append(day)
            hours.append((times.astype("datetime64[h]") - day).astype(np.int8))
            values.append(fof2)
        if station is not None:
            frame = pandas.DataFrame({"day": np.concatenate(days), "utc_hour": np.concatenate(hours), "fof2": np.concatenate(values)})
            frame = frame.groupby(["day", "utc_hour"], as_index=False).agg(fof2=("fof2", "median"), soundings=("fof2", "size"))
            frame.insert(0, "lon", station["lon"])
            frame.insert(0, "lat", station["lat"])
            frame.insert(0, "name", station["name"])
            frame.insert(0, "station", path.name)
            frames.append(frame)
            stations += 1
        if report:
            report(n, len(codes), stations)
    if not frames:
        return 0, 0
    table = pandas.concat(frames, ignore_index=True)        # noqa: F841 (read by the query below)
    con.register("t", table)
    con.sql(f"""COPY (SELECT station, name, lat, lon, CAST(day AS DATE) AS day, CAST(utc_hour AS TINYINT) AS utc_hour,
                      CAST(fof2 AS FLOAT) AS fof2, CAST(soundings AS SMALLINT) AS soundings FROM t ORDER BY station, day, utc_hour)
                TO '{folder / 'sondes.parquet'}' (FORMAT parquet, COMPRESSION zstd)""")
    return stations, len(table)


def build_sonde_muf(source: Path, report=None, memory: str = "8GB", folder: Path = FOLDER, least_score: int = 70,
                    window: str = "3h", apart: float = 0.30) -> tuple:
    """sonde_muf.parquet: foF2 and the factor M(3000)F2 scaled by the ionosondes themselves, by station and
    UTC hour, from answers of GIRO that hold the whole period of a station in one file, <code>.txt, with the
    columns time, CS, foF2, QD, MUF(D), QD, M(D), QD (D of 3000 km).

    A sounding is used when its confidence score is at least `least_score` or it was scaled by hand (999), as
    in sondes. It is then set aside as a failed scaling when its foF2 is more than `apart` (as a fraction)
    away from the median foF2 of the soundings of the station within the `window` centred on it; with fewer
    than three soundings in the window nothing is set aside.

        station, name, lat, lon, day, utc_hour
        fof2             MHz, median of the soundings of the hour that pass the score
        fof2_clean       the same without those set aside
        md_clean         M(D), that is MUF(3000)/foF2, median of the same soundings
        mufd_clean       MUF(3000), MHz, median of the same soundings
        soundings, set_aside

    Returns (stations, rows, soundings, set aside).
    """
    import pandas

    from . import giro

    con = _connection(folder, memory)
    files = sorted(Path(source).glob("*.txt"))
    frames, totals = [], [0, 0]
    for n, path in enumerate(files, 1):
        station = None
        with open(path, encoding="utf-8", errors="replace") as lines:
            for line in lines:
                if not line.startswith("#"):
                    break
                found = giro._LOCATION.search(line)
                if found:
                    lat, ns, lon, ew, code, name = found.groups()
                    lon = float(lon) if ew == "E" else -float(lon)
                    station = (code, name.strip(), float(lat) * (1 if ns == "N" else -1), (lon + 180) % 360 - 180)
        if station is None:
            continue
        raw = pandas.read_csv(path, comment="#", sep=r"\s+", header=None, usecols=[0, 1, 2, 4, 6],
                              names=["time", "cs", "fo", "x1", "mu", "x2", "md", "x3"], dtype=str, on_bad_lines="skip")
        if raw.empty:
            continue
        frame = pandas.DataFrame({"time": pandas.to_datetime(raw["time"].str.rstrip("Z"), errors="coerce")})
        for name in ("cs", "fo", "mu", "md"):
            frame[name] = pandas.to_numeric(raw[name], errors="coerce")
        frame = frame[frame["time"].notna() & (frame["fo"] > 0) & ((frame["cs"] >= least_score) | (frame["cs"] == 999))]
        frame = frame.sort_values("time").drop_duplicates("time").set_index("time")
        if frame.empty:
            continue
        rolling = frame["fo"].rolling(window, center=True, min_periods=3).median()
        frame["kept"] = ~((frame["fo"] / rolling - 1).abs() > apart)            # NaN median: kept
        for name in ("fo", "mu", "md"):
            frame[name + "_k"] = frame[name].where(frame["kept"] & (frame[name] > 0))
        frame["day"], frame["utc_hour"] = frame.index.floor("D"), frame.index.hour
        hourly = frame.groupby(["day", "utc_hour"], as_index=False).agg(
            fof2=("fo", "median"), fof2_clean=("fo_k", "median"), md_clean=("md_k", "median"), mufd_clean=("mu_k", "median"),
            soundings=("fo", "size"), set_aside=("kept", lambda kept: int((~kept).sum())))
        for position, (column, value) in enumerate(zip(("station", "name", "lat", "lon"), station)):
            hourly.insert(position, column, value)
        frames.append(hourly)
        totals[0] += len(frame)
        totals[1] += int((~frame["kept"]).sum())
        if report:
            report(n, len(files), station[0], len(frame), int((~frame["kept"]).sum()))
    if not frames:
        return 0, 0, 0, 0
    table = pandas.concat(frames, ignore_index=True)        # noqa: F841 (read by the query below)
    con.register("t", table)
    con.sql(f"""COPY (SELECT station, name, lat, lon, CAST(day AS DATE) AS day, CAST(utc_hour AS TINYINT) AS utc_hour,
                      CAST(fof2 AS FLOAT) AS fof2, CAST(fof2_clean AS FLOAT) AS fof2_clean, CAST(md_clean AS FLOAT) AS md_clean,
                      CAST(mufd_clean AS FLOAT) AS mufd_clean, CAST(soundings AS SMALLINT) AS soundings,
                      CAST(set_aside AS SMALLINT) AS set_aside FROM t ORDER BY station, day, utc_hour)
                TO '{folder / 'sonde_muf.parquet'}' (FORMAT parquet, COMPRESSION zstd)""")
    return len(frames), len(table), totals[0], totals[1]


SONDE_HOP, SONDE_RADIUS, SONDE_SHORTEST = 3000.0, 1000.0, 1000.0


def build_sonde_predictions(years, median_file: Path = None, report=None, memory: str = "8GB", force: bool = False,
                            folder: Path = FOLDER, hop: float = SONDE_HOP, radius: float = SONDE_RADIUS,
                            shortest: float = SONDE_SHORTEST, least_hours: int = 1000, sky_of=None,
                            product: str = "uqrg", target_folder: Path = None) -> list:
    """Write sonde_predictions/<year>.parquet: for the pairs of beacon and locator whose points of reflection
    all have an ionosonde within `radius` km, the MUF of the short path each hour, three times over: with the
    foF2 of the monthly median, with that median corrected by TEC, and with the foF2 that the ionosonde
    measured in that hour.

    The geometry is fixed so that the points are: hops = the fewest of at most `hop` km; the points that matter
    are the middle of the path for one hop and the middle of the first and of the last hop for more. At each
    point the MUF is that of Recommendation ITU-R P.1240-2 for the length of the hop (mufval.itu), with M(3000)F2
    and foE of the monthly median in the three cases: they differ only in foF2. The MUF of the path is the lower
    of the two points. The ionosonde of a point is the nearest one with at least `least_hours` hours in the year.

        beacon, de_grid, day, utc_hour
        km, hops, hop_km
        sonde1, sonde1_km, sonde2, sonde2_km     the ionosonde of each point and how far it is from it;
                                                 the second pair is empty for one hop
        muf_med, muf_tec, muf_snd                MHz; empty where a value is missing (no sounding, no TEC)
        muf_trn, muf_ttr                         with the foF2 of the ionosonde carried to the point: times the
                                                 ratio of the monthly median at the point to that at the
                                                 ionosonde, in the same hour; and the same with the medians
                                                 corrected by TEC
        muf_cln, muf_own                         when sonde_muf exists: with the foF2 of the ionosonde without
                                                 the soundings set aside, and with that foF2 and the M(3000)F2
                                                 scaled by the ionosonde in place of that of the median
        fof2_med1, fof2_tec1, fof2_snd1, fof2_med2, fof2_tec2, fof2_snd2    foF2 at each point, MHz

    Pairs: those of the table of cases of the year, beacons in use, between `shortest` and three hops.
    For a product other than uqrg, the table keeps the keys and only the columns that change with the
    product (muf_tec, muf_ttr, fof2_tec1, fof2_tec2).
    Returns [(year, pairs, rows)].
    """
    import pandas

    from . import geo, itu, median, pilot, tecgrid

    median_file = median_file or median.TARGET
    sky_of = sky_of or (lambda year: pilot.Ionosphere.of_year(year, median_file, folder=tecgrid.yearly_folder(product)))
    target_folder = target_folder or folder / ("sonde_predictions" if product == "uqrg" else f"sonde_predictions_{product}")
    reduced = product != "uqrg"
    con = _connection(target_folder, memory)
    names = ", ".join(f"'{name}'" for name in beacons.used())
    done = []
    for year in years:
        files = [str(p) for p in sorted((folder / "cases").glob(f"{year}-*.parquet"))]
        target = target_folder / f"{year}.parquet"
        if not files or not (folder / "sondes.parquet").is_file():
            continue
        if target.is_file() and not force:
            done.append((year, None, con.sql(f"SELECT count(*) FROM '{target}'").fetchall()[0][0]))
            if report:
                report(*done[-1])
            continue
        have = con.sql(f"""SELECT station, any_value(lat), any_value(lon) FROM '{folder / 'sondes.parquet'}'
                           WHERE year(day) = {year} GROUP BY station HAVING count(*) >= {least_hours}""").fetchall()
        pairs = con.sql(f"SELECT DISTINCT beacon, de_grid FROM read_parquet({files}) WHERE beacon IN ({names}) AND de_grid IS NOT NULL ORDER BY ALL").fetchall()
        where = {code: (la, lo) for code, la, lo in have}
        chosen = []
        for beacon, grid in pairs:
            a, b = beacons.place(beacon), geo.grid_centre(grid)
            length, point = geo.along(a, b, geo.SHORT)
            hops = max(1, int(np.ceil(length / hop)))
            if length < shortest or hops > 3 or not have:
                continue
            each = length / hops
            spots = [point(km) for km in ([length / 2] if hops == 1 else [each / 2, length - each / 2])]
            nearest = [min((geo.distance(lat, lon, la, lo), code) for code, la, lo in have) for lat, lon in spots]
            if all(d <= radius for d, _ in nearest):
                chosen.append((beacon, grid, length, hops, each, spots, nearest))
        try:
            sky = sky_of(year) if chosen else None
        except (FileNotFoundError, KeyError):
            continue
        frames = []
        if chosen:
            days = np.array(sky.days, dtype="datetime64[D]")
            index = {day: i for i, day in enumerate(days)}
            measured = {}
            for code in sorted({code for *_, nearest in chosen for _, code in nearest}):
                grid_of = np.full((days.size, 24), np.nan, dtype=np.float32)
                got = con.sql(f"SELECT day, utc_hour, fof2 FROM '{folder / 'sondes.parquet'}' WHERE station = '{code}' AND year(day) = {year}").fetchnumpy()
                for day, hour, value in zip(got["day"].astype("datetime64[D]"), got["utc_hour"], got["fof2"]):
                    if day in index:
                        grid_of[index[day], hour] = value
                measured[code] = grid_of
            own = {}
            if (folder / "sonde_muf.parquet").is_file():
                for code in measured:
                    pair = np.full((2, days.size, 24), np.nan, dtype=np.float32)
                    got = con.sql(f"SELECT day, utc_hour, fof2_clean, md_clean FROM '{folder / 'sonde_muf.parquet'}' WHERE station = '{code}' AND year(day) = {year}").fetchnumpy()
                    values = [np.ma.filled(np.ma.asarray(got[name], dtype=np.float32), np.nan) for name in ("fof2_clean", "md_clean")]
                    for day, hour, value, factor in zip(got["day"].astype("datetime64[D]"), got["utc_hour"], *values):
                        if day in index:
                            pair[0, index[day], hour], pair[1, index[day], hour] = value, factor
                    own[code] = np.ma.filled(pair, np.nan) if np.ma.isMaskedArray(pair) else pair
            day_column, hour_column = np.repeat(days, 24), np.tile(np.arange(24, dtype=np.int8), days.size)
            flat = lambda x: np.asarray(x, dtype=np.float32).ravel()                              # noqa: E731
        for n, (beacon, grid, length, hops, each, spots, nearest) in enumerate(chosen, 1):
            at_point = []
            for (lat, lon), (_, code) in zip(spots, nearest):
                fo, m3, fe, root = sky.at(lat, lon, True)
                with np.errstate(all="ignore"):
                    here, _, _, root_here = sky.at(*where[code], True)       # the median at the ionosonde itself
                    kinds = {"med": fo, "tec": fo * root, "snd": measured[code],
                             "trn": measured[code] * fo / here, "ttr": measured[code] * (fo * root) / (here * root_here)}
                    point = {kind: (value, itu.muf(value, m3, fe, each, hop)) for kind, value in kinds.items()}
                    if own:
                        clean, factor = own[code]
                        point["cln"] = (clean, itu.muf(clean, m3, fe, each, hop))
                        point["own"] = (factor, itu.muf(clean, factor, fe, each, hop))
                    at_point.append(point)
            columns = {"beacon": beacon, "de_grid": grid, "day": day_column, "utc_hour": hour_column}
            if not reduced:
                columns.update({"km": np.float32(length), "hops": np.int8(hops), "hop_km": np.float32(each),
                                "sonde1": nearest[0][1], "sonde1_km": np.float32(nearest[0][0]),
                                "sonde2": nearest[1][1] if hops > 1 else None,
                                "sonde2_km": np.float32(nearest[1][0]) if hops > 1 else np.float32(np.nan)})
            muf_kinds = ("tec", "ttr") if reduced else ("med", "tec", "snd", "trn", "ttr") + (("cln", "own") if own else ())
            fof2_kinds = ("tec",) if reduced else ("med", "tec", "snd", "trn", "ttr")
            for kind in muf_kinds:
                columns[f"muf_{kind}"] = flat(np.min([p[kind][1] for p in at_point], axis=0))    # NaN if either is
            for k in (0, 1):
                for kind in fof2_kinds:
                    columns[f"fof2_{kind}{k + 1}"] = flat(at_point[k][kind][0]) if k < len(at_point) else np.float32(np.nan)
            frames.append(pandas.DataFrame(columns))
            if n % 100 == 0:
                sky.cache.clear()
                if report:
                    report(year, n, None, len(chosen))
        rows = 0
        if frames:
            frame = pandas.concat(frames, ignore_index=True)        # noqa: F841
            rows = len(frame)
            con.register("frame", frame)
            floats = [c for c in frame.columns if c.startswith(("muf_", "fof2_", "sonde2_km"))]
            swap = ", ".join(f"nullif(CAST({c} AS FLOAT), 'NaN'::FLOAT) AS {c}" for c in floats)
            replace = "CAST(day AS DATE) AS day" + (", CAST(sonde2 AS VARCHAR) AS sonde2" if not reduced else "")
            if swap:
                replace += ", " + swap
            con.sql(f"""COPY (SELECT * REPLACE ({replace}) FROM frame)
                        TO '{target}' (FORMAT parquet, COMPRESSION zstd)""")
            con.unregister("frame")
        done.append((year, len(chosen), rows))
        if report:
            report(year, len(chosen), rows, len(chosen))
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
    if folder.is_dir():
        for pred in sorted(p for p in folder.iterdir() if p.is_dir() and p.name.startswith("sonde_predictions")):
            if any(pred.glob("*.parquet")):
                con.sql(f"CREATE VIEW {pred.name} AS SELECT * FROM read_parquet('{pred / '*.parquet'}', union_by_name = true)")
    for name in ("hours", "paths", "sondes", "sonde_muf"):
        if (folder / f"{name}.parquet").is_file():
            con.sql(f"CREATE VIEW {name} AS SELECT * FROM '{folder / f'{name}.parquet'}'")
    return con
