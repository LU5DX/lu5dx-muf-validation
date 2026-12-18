"""The base table: what was heard, by day, UTC hour, band, mode and the locators of both ends.

One row for each day, hour, band, transmission mode, locator of the station heard and locator of the skimmer.
Only spots whose two ends have a known place go in, which also drops most of the miscopied callsigns: a
callsign that does not exist is in no callbook. The table has no callsigns, only locators and counts.
"""

from pathlib import Path

import duckdb

from . import paths, places


def build(archive: Path, places_file: Path, target: Path, years=paths.YEARS, con=None) -> dict:
    """Write target (parquet) and return the counts of spots read, kept and left out."""
    con = con or duckdb.connect()
    files = paths.spot_files(archive, years)
    con.sql(f"CREATE OR REPLACE TEMP TABLE skimmer AS {places.skimmers_sql(archive)}")
    con.sql(f"CREATE OR REPLACE TEMP TABLE station AS SELECT dx, grid, level FROM '{places_file}'")
    source = f"""
        SELECT s.ts, {paths.band_case('s.freq')} AS band, s.tx_mode, s.db, s.dx, sk.base AS de,
               st.grid AS dx_grid, st.level AS dx_level, sk.grid AS de_grid
        FROM read_parquet({files}, hive_partitioning = true) s
        LEFT JOIN station st ON st.dx = s.dx
        LEFT JOIN skimmer sk ON sk.de = s.de
        WHERE {paths.band_filter('s.freq')}"""
    target.parent.mkdir(parents=True, exist_ok=True)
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
          ORDER BY day, utc_hour, band, dx_grid, de_grid
        ) TO '{target}' (FORMAT parquet, COMPRESSION zstd)
    """)
    read, no_station, no_skimmer = con.sql(f"""
        SELECT count(*),
               count(*) FILTER (WHERE dx_grid IS NULL),
               count(*) FILTER (WHERE dx_grid IS NOT NULL AND de_grid IS NULL)
        FROM ({source})""").fetchall()[0]
    rows, kept, region = con.sql(f"""
        SELECT count(*), coalesce(sum(spots), 0), coalesce(sum(spots) FILTER (WHERE dx_level = 'region'), 0)
        FROM '{target}'""").fetchall()[0]
    return {"read": read, "no_station": no_station, "no_skimmer": no_skimmer,
            "kept": int(kept), "region": int(region), "rows": rows}
