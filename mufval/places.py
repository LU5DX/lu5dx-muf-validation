"""Where each station heard was: one row per callsign, from the best source there is.

In this order: a locator already known in the archive (station-grids.csv), the answers of HamQTH and HamDB
(private/call-grids.csv), those of QRZ (private/call-grids-qrz.csv), and last a region (state, province,
prefecture) from station-grids.csv. A QRZ answer marked "dxcc" is the centre of the country, not a position,
and is left out.

The result holds callsigns with callbook data, so it stays in private/.
"""

from pathlib import Path

import duckdb

from . import paths

LOCATOR, REGION = "locator", "region"

# Maidenhead, four characters, from coordinates and back to the centre of the rectangle
GRID4 = ("chr(CAST(65 + floor(({lon} + 180) / 20) AS INT)) || chr(CAST(65 + floor(({lat} + 90) / 10) AS INT))"
         " || CAST(CAST(floor(fmod({lon} + 180, 20) / 2) AS INT) AS VARCHAR)"
         " || CAST(CAST(floor(fmod({lat} + 90, 10)) AS INT) AS VARCHAR)")
LON_OF = "(ascii(substr({g}, 1, 1)) - 65) * 20 - 180 + CAST(substr({g}, 3, 1) AS INT) * 2 + 1.0"
LAT_OF = "(ascii(substr({g}, 2, 1)) - 65) * 10 - 90 + CAST(substr({g}, 4, 1) AS INT) + 0.5"
IS_GRID = "regexp_matches(upper({g}), '^[A-R]{{2}}[0-9]{{2}}')"


def _callbook(path: Path, rank: int, where: str = "TRUE") -> str:
    """SQL for the rows with a locator of a callbook answers file, or an empty set when the file is not there."""
    if not path.is_file():
        return ("SELECT NULL::VARCHAR AS dx, NULL::VARCHAR AS grid, NULL::DOUBLE AS lat, NULL::DOUBLE AS lon, "
                "NULL::VARCHAR AS level, NULL::VARCHAR AS source, 0 AS rank WHERE FALSE")
    grid = "upper(substr(grid, 1, 4))"
    return f"""
        SELECT dx, {grid} AS grid,
               coalesce(TRY_CAST(lat AS DOUBLE), {LAT_OF.format(g=grid)}) AS lat,
               coalesce(TRY_CAST(lon AS DOUBLE), {LON_OF.format(g=grid)}) AS lon,
               '{LOCATOR}' AS level, source, {rank} AS rank
        FROM read_csv('{path}', all_varchar = true)
        WHERE {IS_GRID.format(g="coalesce(grid, '')")} AND {where}"""


def build(archive: Path, target: Path, con=None) -> dict:
    """Write target (parquet) and return what went in, by level and source."""
    con = con or duckdb.connect()
    known = archive / "station-grids.csv"
    grid = GRID4.format(lat="lat", lon="lon")
    con.sql(f"""
        CREATE OR REPLACE TEMP TABLE candidates AS
        SELECT dx, {grid} AS grid, lat, lon, '{LOCATOR}' AS level, source, 1 AS rank
        FROM read_csv('{known}') WHERE level = '{LOCATOR}' AND lat IS NOT NULL AND lon IS NOT NULL
        UNION ALL {_callbook(paths.PRIVATE / "call-grids.csv", 2)}
        UNION ALL {_callbook(paths.PRIVATE / "call-grids-qrz.csv", 3, "coalesce(geoloc, '') <> 'dxcc'")}
        UNION ALL
        SELECT dx, {grid} AS grid, lat, lon, '{REGION}' AS level, source, 4 AS rank
        FROM read_csv('{known}') WHERE level = '{REGION}' AND lat IS NOT NULL AND lon IS NOT NULL
    """)
    target.parent.mkdir(parents=True, exist_ok=True)
    con.sql(f"""
        COPY (
          SELECT dx, grid, round(lat, 3) AS lat, round(lon, 3) AS lon, level, source
          FROM candidates
          WHERE lat BETWEEN -90 AND 90 AND lon BETWEEN -180 AND 180
          QUALIFY row_number() OVER (PARTITION BY dx ORDER BY rank) = 1
          ORDER BY dx
        ) TO '{target}' (FORMAT parquet)
    """)
    rows = con.sql(f"SELECT level, source, count(*) FROM '{target}' GROUP BY ALL ORDER BY 1, 3 DESC").fetchall()
    return {(level, source): count for level, source, count in rows}


def skimmers_sql(archive: Path) -> str:
    """SQL: one row per skimmer callsign as the archive writes it, with the callsign of the station that runs it
    (several receivers of one station count as one skimmer) and its four-character locator."""
    return f"""
        SELECT de, coalesce(nullif(base, ''), de) AS base, upper(substr(grid, 1, 4)) AS grid
        FROM read_csv('{archive / "skimmer-grids.csv"}', all_varchar = true)
        WHERE {IS_GRID.format(g="coalesce(grid, '')")}
        QUALIFY row_number() OVER (PARTITION BY de ORDER BY grid) = 1"""
