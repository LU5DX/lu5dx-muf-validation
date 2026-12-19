"""The base table: what was heard, by day, UTC hour, band, mode and the locators of both ends.

One row for each day, hour, band, transmission mode, locator of the station heard and locator of the skimmer,
in one file a year under out/spots-hourly/.
Only spots whose two ends have a known place go in, which also drops most of the miscopied callsigns: a
callsign that does not exist is in no callbook. The table has no callsigns, only locators and counts.
"""

from pathlib import Path

import duckdb

from . import paths, places


def build(archive: Path, places_file: Path, folder: Path, years=paths.YEARS, report=None, memory: str = "8GB") -> dict:
    """Write one file a year, folder/<year>.parquet, and return the counts of spots read, kept and left out.

    A year at a time, so that the memory needed does not grow with the number of years; DuckDB is told how
    much memory it may take and uses the disk beyond that.
    """
    folder.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.sql(f"SET memory_limit = '{memory}'")
    con.sql(f"SET temp_directory = '{folder / '_tmp'}'")
    con.sql("SET preserve_insertion_order = false")
    con.sql(f"CREATE OR REPLACE TEMP TABLE skimmer AS {places.skimmers_sql(archive)}")
    con.sql(f"CREATE OR REPLACE TEMP TABLE station AS SELECT dx, grid, level FROM '{places_file}'")
    total = {"read": 0, "no_station": 0, "no_skimmer": 0, "kept": 0, "region": 0, "rows": 0, "years": []}
    for year in years:
        files = paths.spot_files(archive, [year])
        if not any((archive / "rbn-parquet" / f"year={year}").glob("**/*.parquet")):
            continue
        source = f"""
            SELECT s.ts, {paths.band_case('s.freq')} AS band, s.tx_mode, s.db, s.dx, sk.base AS de,
                   st.grid AS dx_grid, st.level AS dx_level, sk.grid AS de_grid
            FROM read_parquet({files}, hive_partitioning = true) s
            LEFT JOIN station st ON st.dx = s.dx
            LEFT JOIN skimmer sk ON sk.de = s.de
            WHERE {paths.band_filter('s.freq')}"""
        target = folder / f"{year}.parquet"
        part = folder / f"{year}.part"
        con.sql(f"""
            COPY (
              SELECT CAST(ts AS DATE) AS day, CAST(hour(ts) AS TINYINT) AS utc_hour, band, tx_mode,
                     dx_grid, dx_level, de_grid,
                     count(*) AS spots,
                     count(DISTINCT dx) AS stations,
                     count(DISTINCT de) AS skimmers,
                     max(db) AS max_db
              FROM ({source})
              WHERE dx_grid IS NOT NULL AND de_grid IS NOT NULL
              GROUP BY ALL
            ) TO '{part}' (FORMAT parquet, COMPRESSION zstd)
        """)
        part.replace(target)
        read, no_station, no_skimmer = con.sql(f"""
            SELECT count(*),
                   count(*) FILTER (WHERE st.dx IS NULL),
                   count(*) FILTER (WHERE st.dx IS NOT NULL AND sk.de IS NULL)
            FROM read_parquet({files}, hive_partitioning = true) s
            LEFT JOIN station st ON st.dx = s.dx
            LEFT JOIN skimmer sk ON sk.de = s.de
            WHERE {paths.band_filter('s.freq')}""").fetchall()[0]
        rows, kept, region = con.sql(f"""
            SELECT count(*), coalesce(sum(spots), 0), coalesce(sum(spots) FILTER (WHERE dx_level = 'region'), 0)
            FROM '{target}'""").fetchall()[0]
        for key, value in (("read", read), ("no_station", no_station), ("no_skimmer", no_skimmer),
                           ("kept", int(kept)), ("region", int(region)), ("rows", rows)):
            total[key] += value
        total["years"].append(year)
        if report:
            report(year, rows, int(kept), read)
    return total
