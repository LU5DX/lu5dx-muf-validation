"""Where the data is. The spot archive and the tables of places are not in this repository.

MUFVAL_ARCHIVE names the folder that holds them (rbn-parquet/, station-grids.csv, skimmer-grids.csv); the
commands also take it as --archive.
"""

import os
from pathlib import Path

ARCHIVE = os.environ.get("MUFVAL_ARCHIVE", "")
PRIVATE = Path("private")      # answers of the callbooks and what is built from them; git ignores it
OUT = Path("out")              # tables without callsigns; git ignores it too (they are large)

# band: (lowest, highest) frequency in kHz
BANDS = {"15m": (21000, 21450), "10m": (28000, 29700)}
YEARS = (2015, 2019, 2024)


def archive(given=None) -> Path:
    folder = given or ARCHIVE
    if not folder:
        raise SystemExit("where is the archive? give --archive or set MUFVAL_ARCHIVE")
    folder = Path(folder)
    if not (folder / "rbn-parquet").is_dir():
        raise SystemExit(f"no rbn-parquet/ under {folder}")
    return folder


def spot_files(folder: Path, years) -> list:
    return [str(folder / "rbn-parquet" / f"year={year}" / "**" / "*.parquet") for year in years]


def band_case(column: str = "freq") -> str:
    """SQL: the band of a frequency in kHz, NULL outside the bands of the study."""
    whens = " ".join(f"WHEN {column} BETWEEN {low} AND {high} THEN '{band}'" for band, (low, high) in BANDS.items())
    return f"CASE {whens} END"


def band_filter(column: str = "freq") -> str:
    return "(" + " OR ".join(f"{column} BETWEEN {low} AND {high}" for low, high in BANDS.values()) + ")"
