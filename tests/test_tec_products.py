"""The TEC products: the paths of each product, and the fidelity of the new path against the published one."""

import datetime as dt

import pytest

from mufval import tec, tecgrid


def test_product_names():
    day = dt.date(2026, 1, 1)
    assert tec.name_of(day, "uqrg") == "uqrg0010.26i.Z"
    assert tec.name_of(day, "usrg") == "usrg0010.26i.Z"
    assert tec.name_of(day, "uadg") == "uadg0010.26i.Z"


def test_product_urls():
    day = dt.date(2026, 1, 1)
    assert tec.url_of(day, "uqrg") == ("https://cabrera.upc.edu/upc_ionex_GPSonly-RINEXv3/2026/001_260101.15min/"
                                       "uqrg0010.26i.Z")
    assert tec.url_of(day, "usrg") == ("https://chapman.upc.es/tomion/real-time/quick/archive.usrg/2026/001/"
                                       "global_vtec_movie_since_last_midnight/ionex_file/usrg0010.26i.Z")
    assert tec.url_of(day, "uadg") == ("https://chapman.upc.es/tomion/real-time/quick/archive.uadg/2026/001/"
                                       "global_vtec_movie_since_last_midnight/ionex_file/uadg0010.26i.Z")


def test_product_files_and_folders():
    day = dt.date(2026, 1, 1)
    assert tec.file_of(day, "uqrg").parent == tec.PRODUCTS["uqrg"]["folder"] / "2026"
    assert tec.file_of(day, "usrg").parent == tec.PRODUCTS["usrg"]["folder"] / "2026"
    assert tecgrid.yearly_folder("uqrg").name == "tec-hourly"
    assert tecgrid.yearly_folder("usrg").name == "tec-hourly-usrg"
    assert tecgrid.yearly_folder("uadg").name == "tec-hourly-uadg"


def test_sonde_predictions_fidelity(tmp_path):
    """The reduced path of a real-time product gives the same four columns that change with the product as the
    full path, with the same TEC. The full path of a product writes sonde_predictions/<year>.parquet; the
    reduced one writes only the keys and the columns that change. Skipped where the data set is not there or
    the packages it needs are not installed; both builds write to temporary folders."""
    from mufval import paths

    data = paths.OUT / "data"
    year = 2020
    if not ((data / "cases").is_dir() and (data / "sondes.parquet").is_file()
            and (tecgrid.YEARLY / f"{year}.npz").is_file() and (paths.OUT / "median.npz").is_file()):
        pytest.skip("the fidelity check needs the data set")
    pytest.importorskip("duckdb")
    pytest.importorskip("pandas")
    import duckdb

    from mufval import dataset, median, pilot

    sky = lambda y: pilot.Ionosphere.of_year(y, median.TARGET, folder=tecgrid.YEARLY)
    full = tmp_path / "full"
    reduced = tmp_path / "reduced"
    dataset.build_sonde_predictions([year], median.TARGET, product="uqrg", force=True, target_folder=full, sky_of=sky)
    dataset.build_sonde_predictions([year], median.TARGET, product="usrg", force=True, target_folder=reduced, sky_of=sky)
    con = duckdb.connect()
    con.execute(f"CREATE VIEW whole AS SELECT * FROM '{full / f'{year}.parquet'}'")
    con.execute(f"CREATE VIEW reduced AS SELECT * FROM '{reduced / f'{year}.parquet'}'")
    columns = {r[0] for r in con.execute("DESCRIBE reduced").fetchall()}
    assert columns == {"beacon", "de_grid", "day", "utc_hour", "muf_tec", "muf_ttr", "fof2_tec1", "fof2_tec2"}
    rows = con.execute("SELECT count(*) FROM reduced").fetchone()[0]
    assert rows > 0, "the new path built no rows"
    n = con.execute("""SELECT count(*) FROM whole f JOIN reduced r
                       ON f.beacon = r.beacon AND f.de_grid = r.de_grid AND f.day = r.day AND f.utc_hour = r.utc_hour
                       WHERE f.muf_tec <> r.muf_tec OR (f.muf_tec IS NULL) <> (r.muf_tec IS NULL)
                          OR f.muf_ttr <> r.muf_ttr OR (f.muf_ttr IS NULL) <> (r.muf_ttr IS NULL)
                          OR f.fof2_tec1 <> r.fof2_tec1 OR (f.fof2_tec1 IS NULL) <> (r.fof2_tec1 IS NULL)
                          OR f.fof2_tec2 <> r.fof2_tec2 OR (f.fof2_tec2 IS NULL) <> (r.fof2_tec2 IS NULL)""").fetchone()[0]
    assert n == 0, f"{n:,d} of the {rows:,d} rows differ in one of the reduced columns"
